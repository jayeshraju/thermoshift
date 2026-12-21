# ThermoShift AWS Deployment & Rollback Guide

## Target Region & Cost Posture
- **Preferred Region**: `ap-south-1` (Mumbai)
- **Low-Cost / Free-Tier Design**: HTTP API Gateway, Python 3.12 Lambda (256 MB), DynamoDB `PAY_PER_REQUEST`, Cognito User Pool (up to 50k MAUs Free Tier), Amplify Hosting, and CloudWatch Logs (30-day retention).
- **Recommendation**: Configure an AWS Budgets billing alert before deploying.

## 1. Deploy Backend (AWS SAM)
```powershell
cd thermoshift\backend
sam validate --lint
sam build
sam deploy --guided --region ap-south-1
```
During guided deploy, provide:
- `StackName`: `thermoshift`
- `Parameter Environment`: `prod` (or `dev`)
- `Parameter AllowedOrigin`: your Amplify Hosting URL (e.g. `https://main.<app-id>.amplifyapp.com`)

Note the CloudFormation outputs: `ApiUrl`, `UserPoolId`, `UserPoolClientId`, `TableName`.

## 2. Deploy Frontend (AWS Amplify Hosting)
1. Connect your GitHub repository in AWS Amplify Hosting (`appRoot: frontend`, configured in `amplify.yml`).
2. Add environment variables in Amplify Console:
   - `VITE_API_BASE_URL` = `<ApiUrl>`
   - `VITE_COGNITO_REGION` = `ap-south-1`
   - `VITE_COGNITO_USER_POOL_ID` = `<UserPoolId>`
   - `VITE_COGNITO_CLIENT_ID` = `<UserPoolClientId>`
3. Trigger build and verify `/health`, `/locations`, Cognito sign-up/login, and shift persistence.

## 3. Rollback & Cleanup
- **Rollback a bad SAM deployment**:
  ```powershell
  aws cloudformation rollback-stack --stack-name thermoshift --region ap-south-1
  ```
- **Delete stack completely**:
  ```powershell
  aws cloudformation delete-stack --stack-name thermoshift --region ap-south-1
  ```
  Then remove the Amplify app from the AWS Amplify Console.
