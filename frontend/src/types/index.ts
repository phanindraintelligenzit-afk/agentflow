export interface UserResponse {
  id: string
  email: string
  full_name: string | null
  avatar_url: string | null
  provider: string
  role: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface OrganizationResponse {
  id: string
  name: string
  slug: string
  description: string | null
  owner_id: string
  plan: string
  logo_url: string | null
  settings: Record<string, any>
  created_at: string
  updated_at: string
}

export interface OrganizationMemberResponse {
  id: string
  organization_id: string
  user_id: string
  user: UserResponse
  role: string
  joined_at: string
}

export interface AgentResponse {
  id: string
  organization_id: string
  name: string
  slug: string
  description: string | null
  version: string
  category: string | null
  tags: string[]
  is_public: boolean
  is_verified: boolean
  manifest: Record<string, any>
  docker_image: string | null
  source_code_url: string | null
  documentation_url: string | null
  icon: string | null
  downloads: number
  rating: number
  created_at: string
  updated_at: string
}

export interface AgentVersionResponse {
  id: string
  agent_id: string
  version: string
  manifest: Record<string, any>
  changelog: string | null
  docker_image: string | null
  created_at: string
}

export interface AgentTemplateResponse {
  id: string
  name: string
  slug: string
  category: string
  description: string | null
  long_description: string | null
  icon: string | null
  tags: string[]
  difficulty: string
  estimated_setup_time: string | null
  manifest: Record<string, any>
  config_schema: Record<string, any>
  requirements: string[]
  documentation_markdown: string | null
  is_featured: boolean
  created_at: string
  updated_at: string
}

export interface ExecutionResponse {
  id: string
  organization_id: string
  agent_id: string | null
  agent_version: string | null
  status: string
  input_data: Record<string, any>
  output_data: Record<string, any> | null
  config: Record<string, any> | null
  started_by_id: string | null
  started_at: string
  completed_at: string | null
  error_message: string | null
  trace_id: string | null
  metadata: Record<string, any>
  steps: ExecutionStepResponse[]
  human_tasks: HumanTaskResponse[]
}

export interface ExecutionStepResponse {
  id: string
  execution_id: string
  step_name: string
  node_name: string | null
  status: string
  input_data: Record<string, any> | null
  output_data: Record<string, any> | null
  started_at: string | null
  completed_at: string | null
  duration_ms: number | null
  error_message: string | null
  retry_count: number
}

export interface HumanTaskResponse {
  id: string
  execution_id: string
  step_name: string
  assigned_to_id: string | null
  organization_id: string
  title: string
  description: string | null
  context: Record<string, any>
  required_action: string
  options: Record<string, any>[] | null
  status: string
  response: Record<string, any> | null
  created_at: string
  completed_at: string | null
  expires_at: string | null
}

export interface APIKeyResponse {
  id: string
  organization_id: string
  name: string
  key_prefix: string
  scopes: string[]
  last_used_at: string | null
  expires_at: string | null
  revoked_at: string | null
  created_at: string
}

export interface AgentReviewResponse {
  id: string
  agent_id: string
  user_id: string
  user: UserResponse
  rating: number
  title: string | null
  body: string | null
  created_at: string
}

export interface MarketplaceSearchResponse {
  items: AgentResponse[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface Token {
  access_token: string
  refresh_token: string
  token_type: string
  expires_in: number
}

export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export interface ExecutionStreamEvent {
  type: string
  execution_id: string
  step_name?: string
  node_name?: string
  data?: Record<string, any>
  timestamp: string
}