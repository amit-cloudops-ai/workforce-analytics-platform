# module: compute

Terraform interface for the aggregator and shared health-snapshot Lambda
functions. Resource implementation is WFA-017; the health-snapshot schedule
and alarm integration are completed by WFA-025/WFA-034.

Inputs: common project/environment/region/tags, `table_names`, `package_dir`.
Output: `function_names`, the stable aggregator and health-snapshot names.

This WFA-003 interface module creates no AWS resources.
