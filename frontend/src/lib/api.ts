const API_BASE = '/api/v1'

class ApiClient {
  private token: string | null = null
  
  setToken(token: string | null) {
    this.token = token
  }
  
  private async request<T>(endpoint: string, options: RequestInit = {}): Promise<T> {
    const headers: HeadersInit = {
      'Content-Type': 'application/json',
      ...options.headers,
    }
    
    if (this.token) {
      ;(headers as Record<string, string>)['Authorization'] = `Bearer ${this.token}`
    }
    
    const response = await fetch(`${API_BASE}${endpoint}`, {
      ...options,
      headers,
    })
    
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: 'Request failed' }))
      throw new Error(error.detail || `HTTP ${response.status}`)
    }
    
    if (response.status === 204) {
      return undefined as T
    }
    
    return response.json()
  }
  
  async login(email: string, password: string) {
    return this.request<{ access_token: string; refresh_token: string; token_type: string; expires_in: number }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
  }
  
  async register(data: { email: string; password: string; full_name?: string }) {
    return this.request<{ access_token: string; refresh_token: string; token_type: string; expires_in: number }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }
  
  async refreshToken(refreshToken: string) {
    return this.request<{ access_token: string; refresh_token: string; token_type: string; expires_in: number }>('/auth/refresh', {
      method: 'POST',
      body: JSON.stringify({ refresh_token: refreshToken }),
    })
  }
  
  async getMe() {
    return this.request<{ id: string; email: string; full_name: string | null; avatar_url: string | null; provider: string; role: string; is_active: boolean; created_at: string; updated_at: string }>('/auth/me')
  }
  
  // Organizations
  async getOrganizations() {
    return this.request<Array<{ id: string; name: string; slug: string; description: string | null; owner_id: string; plan: string; logo_url: string | null; settings: Record<string, any>; created_at: string; updated_at: string }>>('/orgs')
  }
  
  async createOrganization(data: { name: string; slug: string; description?: string }) {
    return this.request<{ id: string; name: string; slug: string; description: string | null; owner_id: string; plan: string; logo_url: string | null; settings: Record<string, any>; created_at: string; updated_at: string }>('/orgs', {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }
  
  // Agents
  async getAgents(orgId: string, page = 1, pageSize = 20) {
    return this.request<{ items: any[]; total: number; page: number; page_size: number; total_pages: number }>(`/orgs/${orgId}/agents?page=${page}&page_size=${pageSize}`)
  }
  
  async createAgent(orgId: string, data: any) {
    return this.request<any>(`/orgs/${orgId}/agents`, {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }
  
  async getAgent(agentId: string) {
    return this.request<any>(`/agents/${agentId}`)
  }
  
  async updateAgent(agentId: string, data: any) {
    return this.request<any>(`/agents/${agentId}`, {
      method: 'PATCH',
      body: JSON.stringify(data),
    })
  }
  
  async publishAgent(agentId: string) {
    return this.request<any>(`/agents/${agentId}/publish`, { method: 'POST' })
  }
  
  // Templates
  async getTemplates(category?: string, featured?: boolean) {
    const params = new URLSearchParams()
    if (category) params.append('category', category)
    if (featured) params.append('featured', 'true')
    return this.request<any[]>(`/templates?${params.toString()}`)
  }
  
  async getTemplate(templateId: string) {
    return this.request<any>(`/templates/${templateId}`)
  }
  
  // Executions
  async getExecutions(orgId: string, page = 1, pageSize = 20, status?: string) {
    const params = new URLSearchParams({ page: String(page), page_size: String(pageSize) })
    if (status) params.append('status', status)
    return this.request<{ items: any[]; total: number; page: number; page_size: number; total_pages: number }>(`/orgs/${orgId}/executions?${params.toString()}`)
  }
  
  async createExecution(orgId: string, data: { agent_id: string; agent_version?: string; input_data: any; config?: any }) {
    return this.request<any>(`/orgs/${orgId}/executions`, {
      method: 'POST',
      body: JSON.stringify(data),
    })
  }
  
  async getExecution(executionId: string) {
    return this.request<any>(`/executions/${executionId}`)
  }
  
  // Marketplace
  async searchMarketplace(params: {
    query?: string
    category?: string
    tags?: string[]
    is_verified?: boolean
    sort_by?: string
    sort_order?: string
    page?: number
    page_size?: number
  }) {
    const searchParams = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined) {
        if (Array.isArray(value)) {
          value.forEach(v => searchParams.append(key, v))
        } else {
          searchParams.append(key, String(value))
        }
      }
    })
    return this.request<{ items: any[]; total: number; page: number; page_size: number; total_pages: number }>(`/marketplace/search?${searchParams.toString()}`)
  }
}

export const api = new ApiClient()