using System;
using System.Drawing;
using System.Windows.Forms;

namespace JunoMockERP
{
    public class MainForm : Form
    {
        private TextBox txtInvoiceNo = null!;
        private TextBox txtInvoiceDate = null!;
        private TextBox txtVendorName = null!;
        private TextBox txtVendorGSTIN = null!;
        private ComboBox cmbDocType = null!;
        private DataGridView gridItems = null!;
        private TextBox txtSubtotal = null!;
        private TextBox txtGrandTotal = null!;
        private Button btnSave = null!;
        private Button btnClear = null!;
        private Label lblStatus = null!;
        private ListBox lstSavedEntries = null!;

        public MainForm()
        {
            InitializeComponent();
        }

        private void InitializeComponent()
        {
            this.Text = "Juno ERP - Purchase & Inventory Management v3.0";
            this.Size = new Size(950, 680);
            this.StartPosition = FormStartPosition.CenterScreen;
            this.BackColor = Color.FromArgb(245, 247, 250);
            this.Font = new Font("Segoe UI", 9.5f, FontStyle.Regular);

            // Header Banner
            Panel pnlHeader = new Panel
            {
                Dock = DockStyle.Top,
                Height = 60,
                BackColor = Color.FromArgb(24, 37, 55)
            };
            Label lblTitle = new Label
            {
                Text = "JUNO ENTERPRISE ERP - PURCHASE ENTRY",
                ForeColor = Color.White,
                Font = new Font("Segoe UI", 12f, FontStyle.Bold),
                Location = new Point(20, 16),
                AutoSize = true
            };
            pnlHeader.Controls.Add(lblTitle);
            this.Controls.Add(pnlHeader);

            // GroupBox: Invoice Header Details
            GroupBox grpHeader = new GroupBox
            {
                Text = "Invoice & Vendor Header Details",
                Location = new Point(20, 75),
                Size = new Size(900, 140),
                ForeColor = Color.FromArgb(40, 50, 65)
            };

            // Doc Type
            Label lblDocType = new Label { Text = "Doc Type:", Location = new Point(15, 30), AutoSize = true };
            cmbDocType = new ComboBox
            {
                Name = "cmbDocType",
                AccessibleName = "Document Type",
                Location = new Point(110, 27),
                Width = 160,
                DropDownStyle = ComboBoxStyle.DropDownList
            };
            cmbDocType.Items.AddRange(new object[] { "Purchase Invoice", "Purchase Order", "Debit Note" });
            cmbDocType.SelectedIndex = 0;

            // Invoice No
            Label lblInvNo = new Label { Text = "Invoice No:", Location = new Point(300, 30), AutoSize = true };
            txtInvoiceNo = new TextBox
            {
                Name = "txtInvoiceNo",
                AccessibleName = "Invoice Number",
                Location = new Point(390, 27),
                Width = 180
            };

            // Invoice Date
            Label lblInvDate = new Label { Text = "Date (YYYY-MM-DD):", Location = new Point(600, 30), AutoSize = true };
            txtInvoiceDate = new TextBox
            {
                Name = "txtInvoiceDate",
                AccessibleName = "Invoice Date",
                Location = new Point(740, 27),
                Width = 140,
                Text = DateTime.Now.ToString("yyyy-MM-dd")
            };

            // Vendor Name
            Label lblVendor = new Label { Text = "Vendor Name:", Location = new Point(15, 75), AutoSize = true };
            txtVendorName = new TextBox
            {
                Name = "txtVendorName",
                AccessibleName = "Vendor Name",
                Location = new Point(110, 72),
                Width = 460
            };

            // Vendor GSTIN
            Label lblGSTIN = new Label { Text = "Vendor GSTIN:", Location = new Point(600, 75), AutoSize = true };
            txtVendorGSTIN = new TextBox
            {
                Name = "txtVendorGSTIN",
                AccessibleName = "Vendor GSTIN",
                Location = new Point(740, 72),
                Width = 140
            };

            grpHeader.Controls.AddRange(new Control[] {
                lblDocType, cmbDocType,
                lblInvNo, txtInvoiceNo,
                lblInvDate, txtInvoiceDate,
                lblVendor, txtVendorName,
                lblGSTIN, txtVendorGSTIN
            });
            this.Controls.Add(grpHeader);

            // GroupBox: Items DataGridView
            GroupBox grpItems = new GroupBox
            {
                Text = "Itemized Particulars",
                Location = new Point(20, 225),
                Size = new Size(900, 210),
                ForeColor = Color.FromArgb(40, 50, 65)
            };

            gridItems = new DataGridView
            {
                Name = "gridItems",
                AccessibleName = "Invoice Items Grid",
                Location = new Point(15, 25),
                Size = new Size(865, 170),
                BackgroundColor = Color.White,
                RowHeadersVisible = true,
                AllowUserToAddRows = true,
                AutoSizeColumnsMode = DataGridViewAutoSizeColumnsMode.Fill
            };
            gridItems.Columns.Add("colDesc", "Item Description");
            gridItems.Columns.Add("colQty", "Quantity");
            gridItems.Columns.Add("colRate", "Unit Rate (INR)");
            gridItems.Columns.Add("colTotal", "Total (INR)");

            grpItems.Controls.Add(gridItems);
            this.Controls.Add(grpItems);

            // Summary & Actions Panel
            GroupBox grpSummary = new GroupBox
            {
                Text = "Summary & Actions",
                Location = new Point(20, 445),
                Size = new Size(900, 180),
                ForeColor = Color.FromArgb(40, 50, 65)
            };

            // Subtotal
            Label lblSub = new Label { Text = "Subtotal:", Location = new Point(15, 30), AutoSize = true };
            txtSubtotal = new TextBox
            {
                Name = "txtSubtotal",
                AccessibleName = "Subtotal",
                Location = new Point(100, 27),
                Width = 140
            };

            // Grand Total
            Label lblGrand = new Label { Text = "Grand Total:", Location = new Point(270, 30), AutoSize = true, Font = new Font("Segoe UI", 9.5f, FontStyle.Bold) };
            txtGrandTotal = new TextBox
            {
                Name = "txtGrandTotal",
                AccessibleName = "Grand Total",
                Location = new Point(360, 27),
                Width = 160,
                Font = new Font("Segoe UI", 10f, FontStyle.Bold),
                ForeColor = Color.FromArgb(16, 120, 60)
            };

            // Save Button
            btnSave = new Button
            {
                Name = "btnSave",
                AccessibleName = "Save Entry",
                Text = "✓ Save & Post Entry (F2)",
                Location = new Point(550, 22),
                Size = new Size(180, 38),
                BackColor = Color.FromArgb(16, 140, 80),
                ForeColor = Color.White,
                FlatStyle = FlatStyle.Flat,
                Font = new Font("Segoe UI", 9.5f, FontStyle.Bold),
                Cursor = Cursors.Hand
            };
            btnSave.Click += BtnSave_Click;

            // Clear Button
            btnClear = new Button
            {
                Name = "btnClear",
                AccessibleName = "Clear Form",
                Text = "Clear",
                Location = new Point(745, 22),
                Size = new Size(130, 38),
                BackColor = Color.FromArgb(200, 50, 50),
                ForeColor = Color.White,
                FlatStyle = FlatStyle.Flat,
                Cursor = Cursors.Hand
            };
            btnClear.Click += BtnClear_Click;

            // Status Label
            lblStatus = new Label
            {
                Name = "lblStatus",
                AccessibleName = "Status Message",
                Text = "Status: Ready for data entry",
                Location = new Point(15, 75),
                AutoSize = true,
                ForeColor = Color.FromArgb(50, 100, 150),
                Font = new Font("Segoe UI", 9.5f, FontStyle.Bold)
            };

            // Saved Entries ListBox for visual confirmation
            Label lblHistory = new Label { Text = "Posted Records Log:", Location = new Point(15, 100), AutoSize = true };
            lstSavedEntries = new ListBox
            {
                Name = "lstSavedEntries",
                Location = new Point(150, 98),
                Size = new Size(725, 65)
            };

            grpSummary.Controls.AddRange(new Control[] {
                lblSub, txtSubtotal,
                lblGrand, txtGrandTotal,
                btnSave, btnClear,
                lblStatus, lblHistory, lstSavedEntries
            });
            this.Controls.Add(grpSummary);
        }

        private void BtnSave_Click(object? sender, EventArgs e)
        {
            if (string.IsNullOrWhiteSpace(txtInvoiceNo.Text) || string.IsNullOrWhiteSpace(txtVendorName.Text))
            {
                lblStatus.Text = "Status: ⚠️ Error - Invoice Number and Vendor Name are required!";
                lblStatus.ForeColor = Color.Red;
                return;
            }

            string logEntry = $"[{DateTime.Now:HH:mm:ss}] Saved Invoice #{txtInvoiceNo.Text} | Vendor: {txtVendorName.Text} | Total: ₹{txtGrandTotal.Text}";
            lstSavedEntries.Items.Insert(0, logEntry);
            lblStatus.Text = $"Status: ✅ Successfully Posted Invoice #{txtInvoiceNo.Text} into Ledger!";
            lblStatus.ForeColor = Color.DarkGreen;
        }

        private void BtnClear_Click(object? sender, EventArgs e)
        {
            txtInvoiceNo.Clear();
            txtVendorName.Clear();
            txtVendorGSTIN.Clear();
            txtSubtotal.Clear();
            txtGrandTotal.Clear();
            gridItems.Rows.Clear();
            lblStatus.Text = "Status: Ready for data entry";
            lblStatus.ForeColor = Color.FromArgb(50, 100, 150);
        }
    }
}
