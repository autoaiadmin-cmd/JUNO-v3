import aiosqlite
from datetime import datetime
import json
import logging
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field
from juno_core.config import settings

logger = logging.getLogger("juno.agent_memory")


class LearnedRule(BaseModel):
    rule_id: str
    recipe_id: str
    target_app: str
    control_id: Optional[str] = None
    rule_type: str = Field(..., description="typing_strategy | delay_override | popup_handler | retry_policy")
    rule_value: Dict[str, Any] = Field(default_factory=dict)
    reason: str = Field(..., description="Explanation of why this rule was learned from past mistakes")
    confidence: float = 1.0
    times_applied: int = 0
    created_at: str = Field(default_factory=lambda: datetime.now().isoformat())


class MistakeEvent(BaseModel):
    mistake_id: str
    recipe_id: str
    step_id: str
    target_app: str
    error_message: str
    observed_state: Optional[str] = None
    correction_applied: str
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


class AgentMemoryStore:
    """
    Continuous Learning & Memory Store.
    Records execution mistakes, control quirks, and application timing lessons,
    synthesizing adaptive execution rules so agents never repeat past mistakes.
    """

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or settings.db_path
        self._init_done = False

    async def _init_db(self):
        if self._init_done:
            return
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS agent_learned_rules (
                    rule_id TEXT PRIMARY KEY,
                    recipe_id TEXT NOT NULL,
                    target_app TEXT NOT NULL,
                    control_id TEXT,
                    rule_type TEXT NOT NULL,
                    rule_value TEXT NOT NULL,
                    reason TEXT NOT NULL,
                    confidence REAL DEFAULT 1.0,
                    times_applied INTEGER DEFAULT 0,
                    created_at TEXT NOT NULL
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS agent_mistake_logs (
                    mistake_id TEXT PRIMARY KEY,
                    recipe_id TEXT NOT NULL,
                    step_id TEXT NOT NULL,
                    target_app TEXT NOT NULL,
                    error_message TEXT NOT NULL,
                    observed_state TEXT,
                    correction_applied TEXT NOT NULL,
                    timestamp TEXT NOT NULL
                )
            """)
            await db.commit()
            self._init_done = True

    async def get_active_rules(self, recipe_id: str, target_app: str) -> List[LearnedRule]:
        await self._init_db()
        rules = []
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM agent_learned_rules WHERE recipe_id = ? OR target_app = ?",
                (recipe_id, target_app)
            )
            rows = await cursor.fetchall()
            for r in rows:
                rules.append(LearnedRule(
                    rule_id=r["rule_id"],
                    recipe_id=r["recipe_id"],
                    target_app=r["target_app"],
                    control_id=r["control_id"],
                    rule_type=r["rule_type"],
                    rule_value=json.loads(r["rule_value"]),
                    reason=r["reason"],
                    confidence=r["confidence"],
                    times_applied=r["times_applied"],
                    created_at=r["created_at"]
                ))
        return rules

    async def record_mistake_and_learn(
        self,
        recipe_id: str,
        step_id: str,
        target_app: str,
        error_msg: str,
        correction_applied: str,
        observed_state: Optional[str] = None
    ) -> Optional[LearnedRule]:
        """
        Logs a mistake and automatically synthesizes a learned rule to prevent future occurrence.
        """
        await self._init_db()
        mistake_id = f"mistake_{int(datetime.now().timestamp())}_{step_id}"
        
        async with aiosqlite.connect(self.db_path) as db:
            # 1. Log mistake
            await db.execute("""
                INSERT INTO agent_mistake_logs 
                (mistake_id, recipe_id, step_id, target_app, error_message, observed_state, correction_applied, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                mistake_id, recipe_id, step_id, target_app, error_msg,
                observed_state or "", correction_applied, datetime.now().isoformat()
            ))
            
            # 2. Synthesize Adaptation Rule
            rule_id = f"rule_{recipe_id}_{step_id}"
            new_rule = None
            
            # Rule Type A: Fast typing dropped characters -> Switch to atomic paste
            if "mismatch" in error_msg.lower() or "truncated" in error_msg.lower():
                new_rule = LearnedRule(
                    rule_id=rule_id,
                    recipe_id=recipe_id,
                    target_app=target_app,
                    control_id=step_id,
                    rule_type="typing_strategy",
                    rule_value={"use_atomic_clean_write": True, "extra_delay": 0.3},
                    reason=f"Field value was dropped or corrupted during typing. Learned to use atomic clean clipboard write."
                )
            # Rule Type B: Element timing / window focus issue
            elif "not found" in error_msg.lower() or "timeout" in error_msg.lower():
                new_rule = LearnedRule(
                    rule_id=rule_id,
                    recipe_id=recipe_id,
                    target_app=target_app,
                    control_id=step_id,
                    rule_type="delay_override",
                    rule_value={"timeout_seconds": 12.0, "pre_step_delay": 0.8},
                    reason=f"Target element took longer to render. Learned to increase discovery timeout and add pre-step delay."
                )
            else:
                new_rule = LearnedRule(
                    rule_id=rule_id,
                    recipe_id=recipe_id,
                    target_app=target_app,
                    control_id=step_id,
                    rule_type="retry_policy",
                    rule_value={"max_step_retries": 3, "post_step_verify": True},
                    reason=f"Encountered error: '{error_msg}'. Learned to apply 3 automatic retries with post-step verification."
                )
                
            if new_rule:
                await db.execute("""
                    INSERT OR REPLACE INTO agent_learned_rules
                    (rule_id, recipe_id, target_app, control_id, rule_type, rule_value, reason, confidence, times_applied, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    new_rule.rule_id, new_rule.recipe_id, new_rule.target_app,
                    new_rule.control_id, new_rule.rule_type, json.dumps(new_rule.rule_value),
                    new_rule.reason, new_rule.confidence, new_rule.times_applied, new_rule.created_at
                ))
                
            await db.commit()
            logger.info(f"Agent Memory: Logged mistake '{mistake_id}' and synthesized adaptive rule '{rule_id}'.")
            return new_rule

    async def get_memory_summary(self, recipe_id: str) -> Dict[str, Any]:
        await self._init_db()
        rules = await self.get_active_rules(recipe_id, "")
        mistakes = []
        
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM agent_mistake_logs WHERE recipe_id = ? ORDER BY timestamp DESC LIMIT 20",
                (recipe_id,)
            )
            rows = await cursor.fetchall()
            for r in rows:
                mistakes.append(dict(r))
                
        return {
            "recipe_id": recipe_id,
            "total_learned_rules": len(rules),
            "learned_rules": [r.model_dump() for r in rules],
            "recent_mistakes": mistakes
        }


agent_memory_store = AgentMemoryStore()
