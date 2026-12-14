variable "project" {
  description = "Name prefix for every resource"
  type        = string
  default     = "taskflow"
}

variable "region" {
  description = "AWS region (Mumbai by default)"
  type        = string
  default     = "ap-south-1"
}

variable "github_repo" {
  description = "GitHub repo allowed to deploy, as owner/name"
  type        = string
  default     = "jithinjacob07/taskflow-api"
}

variable "image_tag" {
  description = "Container image tag to run. CI overrides this on each deploy."
  type        = string
  default     = "latest"
}

variable "desired_count" {
  description = "Number of API containers"
  type        = number
  default     = 1
}
