# ThermoShift DynamoDB Schema

## Single-Table Design (`ThermoShiftTable`)

ThermoShift uses one on-demand DynamoDB table (`PAY_PER_REQUEST`) with Point-In-Time Recovery enabled. Every item is partitioned by `USER#<user_id>` so workers can never access another user's records and normal queries never use `Scan`.

### Keys & Indexes
- **Primary Key**: `PK` (HASH, String), `SK` (RANGE, String)
- **GSI1**: `GSI1PK` (HASH, String), `GSI1SK` (RANGE, String), Projection: `ALL`

### Entity Patterns

| Entity | `PK` | `SK` | `GSI1PK` | `GSI1SK` |
| --- | --- | --- | --- | --- |
| User Profile | `USER#<user_id>` | `PROFILE` | — | — |
| Shift Plan | `USER#<user_id>` | `SHIFT#<shift_id>` | `USER#<user_id>` | `SHIFT#<shift_start>#<shift_id>` |

### Access Patterns
1. **Get/Update User Profile**: `GetItem` / `PutItem` on `(PK = USER#<user_id>, SK = PROFILE)`.
2. **Create/Get/Update/Delete Shift**: `PutItem` / `GetItem` / `UpdateItem` / `DeleteItem` on `(PK = USER#<user_id>, SK = SHIFT#<shift_id>)`.
3. **List User Shifts (Paginated & Date-Filtered)**: `Query` on `GSI1` where `GSI1PK = USER#<user_id>` and `GSI1SK BETWEEN SHIFT#<startDate> AND SHIFT#<endDate>\uffff` with `ScanIndexForward = false` and `ExclusiveStartKey`.
4. **Mark Action Completed**: `UpdateItem` on `(PK = USER#<user_id>, SK = SHIFT#<shift_id>)` updating `completedActions`.
5. **Supervisor Review**: `UpdateItem` on `(PK = USER#<worker_id>, SK = SHIFT#<shift_id>)` after verifying `supervisor` or `admin` role in JWT claims.
