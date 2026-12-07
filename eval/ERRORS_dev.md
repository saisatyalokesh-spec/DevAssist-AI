# DEV Error Analysis

Best DEV retriever: `hybrid`.

This file includes DEV misses only. It is not generated from TEST data.

## clean

Pattern: Likely guide overlap or underspecified problem text.

### Query: The customer enters the right email and password but the login says invalid credentials.

- ID: `G011-1`
- Expected: `AUTH-001` - Login Failure
- Top-3:
  1. `AUTH-002` - Password Reset Failure (0.038)
  2. `AUTH-001` - Login Failure (0.037)
  3. `AUTH-005` - SSO Authentication Failure (0.031)
- Matched chunk: `AUTH-002#problem-1` [problem] A customer attempts to reset their password but the process fails, or the reset email never arrives.
- Matched chunk: `AUTH-002#solution-1` [solution] Trigger a new password reset email and confirm the customer completes the flow within the valid time window using a compliant password.
- Matched chunk: `AUTH-002#symptom-3` [symptom] New password is rejected as invalid immediately after reset.

### Query: A user logs in fine but gets permission denied when opening the analytics page.

- ID: `G014-1`
- Expected: `AUTH-004` - Permission Denied
- Top-3:
  1. `CONFIG-003` - User Permission Configuration (0.030)
  2. `AUTH-004` - Permission Denied (0.020)
  3. `COMP-001` - Feature Works for One User but Not Another (0.019)
- Matched chunk: `CONFIG-003#decision-1` [decision] If the permission structure looks correct on paper but access is still denied, suspect a permission-evaluation defect rather than a configuration mistake.
- Matched chunk: `CONFIG-003#problem-1` [problem] An account administrator has configured user roles or permissions in a way that unintentionally blocks legitimate access for one or more users.
- Matched chunk: `CONFIG-003#symptom-2` [symptom] Multiple users on an account report inconsistent access to the same feature.

### Query: The customer's card payment was declined when renewing the subscription.

- ID: `G016-1`
- Expected: `BILL-001` - Payment Failure
- Top-3:
  1. `BILL-002` - Payment Successful but Access Not Updated (0.037)
  2. `BILL-001` - Payment Failure (0.034)
  3. `COMP-011` - Payment Successful but Subscription Webhook Fails (0.033)
- Matched chunk: `BILL-002#cause-3` [cause] The payment was applied to the wrong account or subscription ID.
- Matched chunk: `BILL-002#step-3` [step] Confirm the payment was linked to the correct account/subscription ID.
- Matched chunk: `BILL-002#problem-1` [problem] A customer's payment is confirmed as successful, but their account does not reflect the upgraded plan or restored access.

### Query: Changes made in the mobile app are not showing up in the web app.

- ID: `G024-1`
- Expected: `DATA-001` - Data Synchronization Failure
- Top-3:
  1. `APP-004` - Application Crash (0.035)
  2. `APP-005` - Data Display Error (0.019)
  3. `DATA-001` - Data Synchronization Failure (0.018)
- Matched chunk: `APP-004#problem-1` [problem] The web or mobile application closes, reloads, or becomes unresponsive unexpectedly during normal use.
- Matched chunk: `APP-004#symptom-3` [symptom] Crash logs are generated on mobile devices at the time of the incident.
- Matched chunk: `APP-004#solution-1` [solution] If outdated, guide the customer to update the app. If caused by corrupted local data, clearing the cache resolves it.

## multi_symptom

Pattern: Multi-intent query or competing symptoms across guides.

### Query: Invoices use the wrong currency and report timestamps are off by hours after someone changed the workspace region.

- ID: `G022-3`
- Expected: `CONFIG-004` - Account Configuration Issue
- Top-3:
  1. `BILL-003` - Incorrect Invoice (0.035)
  2. `REP-004` - Incorrect Report Data (0.033)
  3. `APP-005` - Data Display Error (0.027)
- Matched chunk: `BILL-003#cause-3` [cause] Currency or tax configuration mismatch for the account's billing region.
- Matched chunk: `BILL-003#step-3` [step] Verify tax and currency settings match the customer's billing region.
- Matched chunk: `BILL-003#symptom-1` [symptom] Customer reports being charged an incorrect amount.

## noisy_typo

Pattern: Typo/noise sensitivity or weak lexical normalization.

### Query: cant login says invalid credentails but password is right

- ID: `G011-3`
- Expected: `AUTH-001` - Login Failure
- Top-3:
  1. `AUTH-002` - Password Reset Failure (0.039)
  2. `AUTH-001` - Login Failure (0.036)
  3. `COMP-003` - Integration Stops After Credential Rotation (0.031)
- Matched chunk: `AUTH-002#symptom-3` [symptom] New password is rejected as invalid immediately after reset.
- Matched chunk: `AUTH-002#visual-4` [visual] Password field showing a rejected/complexity error after entering a new password
- Matched chunk: `AUTH-002#visual-1` [visual] Password reset link is invalid/expired, or reset email never arrives

### Query: report data doesnt match our source system totals differ

- ID: `G047-3`
- Expected: `COMP-012` - Report Data Differs From Source System
- Top-3:
  1. `REP-004` - Incorrect Report Data (0.038)
  2. `COMP-012` - Report Data Differs From Source System (0.037)
  3. `COMP-004` - Data Synchronization Partially Fails (0.018)
- Matched chunk: `REP-004#visual-1` [visual] Report totals/values do not match the customer's own source data
- Matched chunk: `REP-004#symptom-1` [symptom] Report totals or values differ from the customer's own records.
- Matched chunk: `REP-004#visual-3` [visual] Two versions of the same report from different dates showing inconsistent totals

## paraphrase

Pattern: Vocabulary gap: the query uses terms that differ from guide terminology.

### Query: The server says our credentials aren't valid on every request we send to its endpoints.

- ID: `G001-2`
- Expected: `API-001` - API 401 Unauthorized
- Top-3:
  1. `API-003` - API 500 Internal Server Error (0.037)
  2. `COMP-009` - Integration Works in Test but Fails in Production (0.028)
  3. `AUTH-001` - Login Failure (0.019)
- Matched chunk: `API-003#problem-1` [problem] A customer's well-formed, authenticated API request fails with an HTTP 500 Internal Server Error on the server side.
- Matched chunk: `API-003#symptom-1` [symptom] The request is valid and authenticated but still fails.
- Matched chunk: `API-003#visual-1` [visual] HTTP 500 Internal Server Error returned on API request

### Query: The connection to the customer's Salesforce stopped passing information back and forth after their vendor changed something.

- ID: `G005-2`
- Expected: `API-005` - Third-Party Integration Failure
- Top-3:
  1. `COMP-003` - Integration Stops After Credential Rotation (0.037)
  2. `AUTH-004` - Permission Denied (0.028)
  3. `API-005` - Third-Party Integration Failure (0.020)
- Matched chunk: `COMP-003#problem-1` [problem] A customer's integration was working normally but stopped functioning immediately after they rotated (regenerated) their API credentials.
- Matched chunk: `COMP-003#visual-4` [visual] Integration status showing "Disconnected" right after the customer's credential update
- Matched chunk: `COMP-003#cause-1` [cause] The new credential was not fully propagated to all parts of the customer's integration.

### Query: When the customer opens their home analytics screen half the tiles spin forever and one shows a failure notice.

- ID: `G006-2`
- Expected: `APP-001` - Dashboard Error
- Top-3:
  1. `APP-005` - Data Display Error (0.032)
  2. `APP-001` - Dashboard Error (0.020)
  3. `AUTH-005` - SSO Authentication Failure (0.019)
- Matched chunk: `APP-005#problem-1` [problem] The application shows incorrect, outdated, or garbled data on screen even though the underlying data is correct in the system.
- Matched chunk: `APP-005#symptom-3` [symptom] Issue is a display/rendering problem, not a data loss problem.
- Matched chunk: `APP-005#decision-1` [decision] If the underlying data is correct but the display remains wrong after a refresh, this is a rendering bug, not a data problem.

### Query: What the customer sees is garbled or doesn't match their records, although the underlying figures are fine.

- ID: `G010-2`
- Expected: `APP-005` - Data Display Error
- Top-3:
  1. `REP-004` - Incorrect Report Data (0.035)
  2. `DATA-004` - Duplicate Records (0.034)
  3. `COMP-012` - Report Data Differs From Source System (0.033)
- Matched chunk: `REP-004#problem-1` [problem] A report generates and downloads successfully, but the data within it does not match what the customer expects based on their own records.
- Matched chunk: `REP-004#symptom-1` [symptom] Report totals or values differ from the customer's own records.
- Matched chunk: `REP-004#visual-1` [visual] Report totals/values do not match the customer's own source data

### Query: Signing in through the company's corporate login portal never completes and the user ends up with an error.

- ID: `G015-2`
- Expected: `AUTH-005` - SSO Authentication Failure
- Top-3:
  1. `AUTH-001` - Login Failure (0.031)
  2. `AUTH-003` - Session Expiration (0.030)
  3. `AUTH-005` - SSO Authentication Failure (0.019)
- Matched chunk: `AUTH-001#symptom-1` [symptom] Login page rejects the customer's email and password combination.
- Matched chunk: `AUTH-001#decision-1` [decision] If the account is active, unlocked, and SSO is healthy, but login still fails, treat this as an authentication-service issue rather than a user error.
- Matched chunk: `AUTH-001#problem-1` [problem] A customer is unable to log in to their account despite entering what they believe are correct credentials.

### Query: A feature behaves differently than the customer intended after they changed one of its options.

- ID: `G023-2`
- Expected: `CONFIG-005` - Feature Configuration Issue
- Top-3:
  1. `APP-003` - Feature Not Working (0.036)
  2. `CONFIG-005` - Feature Configuration Issue (0.035)
  3. `COMP-001` - Feature Works for One User but Not Another (0.034)
- Matched chunk: `APP-003#problem-1` [problem] A specific feature does not perform its intended function when the customer attempts to use it, even though the rest of the application works normally.
- Matched chunk: `APP-003#cause-1` [cause] A recent code change introduced a regression in that feature.
- Matched chunk: `APP-003#symptom-1` [symptom] Customer clicks or triggers the feature and nothing happens.

### Query: Uploading the customer list stopped halfway and some entries were turned away.

- ID: `G025-2`
- Expected: `DATA-002` - Data Import Failure
- Top-3:
  1. `REP-005` - Scheduled Report Failure (0.030)
  2. `COMP-004` - Data Synchronization Partially Fails (0.019)
  3. `COMP-011` - Payment Successful but Subscription Webhook Fails (0.018)
- Matched chunk: `REP-005#cause-2` [cause] The report's recipient list or delivery email is misconfigured.
- Matched chunk: `REP-005#step-2` [step] Confirm the configured recipient list and delivery email are correct.

### Query: Everything was fine until the customer changed their credentials, and now connections are being refused.

- ID: `G038-2`
- Expected: `COMP-003` - Integration Stops After Credential Rotation
- Top-3:
  1. `AUTH-004` - Permission Denied (0.032)
  2. `AUTH-001` - Login Failure (0.031)
  3. `AUTH-005` - SSO Authentication Failure (0.025)
- Matched chunk: `AUTH-004#cause-3` [cause] A permission was recently changed or revoked by an account administrator.
- Matched chunk: `AUTH-004#problem-1` [problem] A customer can log in successfully but is blocked from accessing a specific feature, page, or data set they expect to have access to.
- Matched chunk: `AUTH-004#symptom-3` [symptom] Access worked previously and stopped after a role or plan change.

### Query: The payment processor shows the charge as paid yet our system still says unpaid.

- ID: `G046-2`
- Expected: `COMP-011` - Payment Successful but Subscription Webhook Fails
- Top-3:
  1. `BILL-002` - Payment Successful but Access Not Updated (0.037)
  2. `COMP-011` - Payment Successful but Subscription Webhook Fails (0.036)
  3. `BILL-001` - Payment Failure (0.031)
- Matched chunk: `BILL-002#visual-2` [visual] Bank/card statement showing the charge went through
- Matched chunk: `BILL-002#symptom-1` [symptom] Customer confirms the charge appears on their bank/card statement.
- Matched chunk: `BILL-002#visual-3` [visual] Account page still showing the old/expired plan after payment
