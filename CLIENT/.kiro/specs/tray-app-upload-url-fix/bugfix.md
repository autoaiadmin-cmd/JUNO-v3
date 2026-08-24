# Bugfix Requirements Document

## Introduction

The CLIENT tray app's document upload feature fails with connection error "[WinError 10061] No connection could be made because the target machine actively refused it" when attempting to upload documents for autonomous processing. The root cause is a hardcoded localhost URL (`http://127.0.0.1:8765`) at line 262 in `CLIENT/juno_core/shadow/tray_app.py`, while the actual server is running on a remote machine at `http://192.168.173.46:8765`. 

This prevents users from uploading documents from the client tray app, even though the server is accessible and the client has the correct server URL configured in `config.env` as `JUNO_SERVER_URL=http://192.168.173.46:8765`. Other parts of the codebase (shadow learner) correctly use `settings.central_server_url`, demonstrating the expected pattern.

## Bug Analysis

### Current Behavior (Defect)

1.1 WHEN the tray app attempts to upload a document THEN the system sends the request to hardcoded `http://127.0.0.1:8765/api/shadow/upload-and-execute` regardless of the configured server URL

1.2 WHEN the configured server is remote (e.g., `http://192.168.173.46:8765`) THEN the system fails with "[WinError 10061] No connection could be made because the target machine actively refused it"

1.3 WHEN the user has correctly configured `JUNO_SERVER_URL` in the environment THEN the tray app ignores this configuration and still attempts localhost connection

### Expected Behavior (Correct)

2.1 WHEN the tray app attempts to upload a document THEN the system SHALL send the request to the URL specified in `settings.central_server_url` from the configuration

2.2 WHEN the configured server is remote (e.g., `http://192.168.173.46:8765`) THEN the system SHALL successfully connect to and upload the document to the remote server

2.3 WHEN the user has configured `JUNO_SERVER_URL` in the environment THEN the tray app SHALL read and use this value via `settings.central_server_url` for upload requests

### Unchanged Behavior (Regression Prevention)

3.1 WHEN the tray app uploads a document successfully THEN the system SHALL CONTINUE TO display the "⏳ Vision AI Extracting..." notification before upload

3.2 WHEN the upload response is successful (status 200) THEN the system SHALL CONTINUE TO extract and display invoice number, vendor name, grand total, and recipe name from the response

3.3 WHEN a file selection dialog is opened THEN the system SHALL CONTINUE TO filter for documents and images (*.pdf, *.png, *.jpg, *.jpeg, *.xlsx, *.csv)

3.4 WHEN the shadow learner uploads session data THEN the system SHALL CONTINUE TO use `settings.central_server_url` without any changes to its implementation

3.5 WHEN no server URL is configured or it points to localhost THEN the system SHALL CONTINUE TO handle this scenario appropriately (as other parts of the codebase already do)
