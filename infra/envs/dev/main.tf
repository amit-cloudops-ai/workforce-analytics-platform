locals {
  common_tags = {
    Project   = var.project
    Env       = var.environment
    ManagedBy = "terraform"
  }
}

module "data" {
  source      = "../../modules/data"
  project     = var.project
  environment = var.environment
  region      = var.region
  tags        = local.common_tags
}

module "compute" {
  source      = "../../modules/compute"
  project     = var.project
  environment = var.environment
  region      = var.region
  tags        = local.common_tags
  table_names = module.data.table_names
  package_dir = var.lambda_package_dir
}

module "auth" {
  source        = "../../modules/auth"
  project       = var.project
  environment   = var.environment
  region        = var.region
  tags          = local.common_tags
  callback_urls = var.auth_callback_urls
  logout_urls   = var.auth_logout_urls
}

module "api" {
  source                 = "../../modules/api"
  project                = var.project
  environment            = var.environment
  region                 = var.region
  tags                   = local.common_tags
  table_names            = module.data.table_names
  compute_function_names = module.compute.function_names
  user_pool_id           = module.auth.user_pool_id
}

module "frontend" {
  source      = "../../modules/frontend"
  project     = var.project
  environment = var.environment
  region      = var.region
  tags        = local.common_tags
  api_url     = module.api.url
  site_url    = var.site_url
}

module "monitoring" {
  source                 = "../../modules/monitoring"
  project                = var.project
  environment            = var.environment
  region                 = var.region
  tags                   = local.common_tags
  compute_function_names = module.compute.function_names
  api_function_names     = module.api.function_names
  alert_email            = var.alert_email
}
