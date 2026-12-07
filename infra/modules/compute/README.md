# module: compute

Creates the daily aggregator Lambda and the shared EventBridge Scheduler execution role. The role trust policy is limited to the exact aggregator and health-snapshot schedule ARNs; its inline policy can invoke only those two named functions.

The aggregator uses the five table names from the data module, emits EMF success metrics, and runs daily at 01:00 Asia/Kolkata. The health-snapshot Lambda and 15-minute schedule are owned by the monitoring module to avoid a dependency cycle with API Gateway.

Inputs: common project/environment/region/tags, `table_names`, `package_dir`.
Outputs: stable `function_names` and `scheduler_role_arn`.
