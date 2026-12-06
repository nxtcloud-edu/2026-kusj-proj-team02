output "site_url" {
  value = "https://${aws_cloudfront_distribution.web.domain_name}"
}
output "s3_bucket" {
  value = aws_s3_bucket.web.id
}
output "cloudfront_distribution_id" {
  value = aws_cloudfront_distribution.web.id
}
output "ecr_repository_url" {
  value = aws_ecr_repository.app.repository_url
}
output "ec2_instance_id" {
  value = aws_instance.api.id
}
output "rds_endpoint" {
  value     = aws_db_instance.postgres.endpoint
  sensitive = true
}
output "cognito_domain" {
  value = "https://${aws_cognito_user_pool_domain.main.domain}.auth.${var.aws_region}.amazoncognito.com"
}
output "cognito_client_id" {
  value = aws_cognito_user_pool_client.web.id
}
output "cognito_redirect_uri" {
  value = "https://${aws_cloudfront_distribution.web.domain_name}/app/"
}
output "ai_lambda_name" {
  value = aws_lambda_function.ai.function_name
}
