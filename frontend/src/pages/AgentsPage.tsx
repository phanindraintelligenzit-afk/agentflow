import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardFooter, CardHeader, CardTitle } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Badge } from '@/components/ui/Badge'
import { Package, Plus, Search, Edit, Trash2, Play, ExternalLink } from 'lucide-react'
import { api } from '@/lib/api'
import { useAuthStore } from '@/store/authStore'

export function AgentsPage() {
  const { currentOrg } = useAuthStore()
  const [searchQuery, setSearchQuery] = useState('')

  const { data, isLoading } = useQuery({
    queryKey: ['agents', currentOrg?.id, searchQuery],
    queryFn: () => api.getAgents(currentOrg!.id),
    enabled: !!currentOrg,
  })

  const agents = data?.items || []

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">My Agents</h1>
          <p className="text-muted-foreground">Manage your deployed AI agents</p>
        </div>
        <Button asChild>
          <a href="/agents/new">
            <Plus className="mr-2 h-4 w-4" />
            New Agent
          </a>
        </Button>
      </div>

      <div className="relative">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          placeholder="Search agents..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          className="pl-10 w-full max-w-md"
        />
      </div>

      {isLoading ? (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {[...Array(6)].map((_, i) => (
            <Card key={i} className="animate-pulse">
              <CardContent className="pt-6">
                <div className="h-32 bg-muted rounded-lg" />
                <div className="mt-4 space-y-3">
                  <div className="h-4 bg-muted rounded w-3/4" />
                  <div className="h-4 bg-muted rounded w-1/2" />
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : agents.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <Package className="mx-auto h-12 w-12 text-muted-foreground" />
            <h3 className="mt-4 text-lg font-medium">No agents yet</h3>
            <p className="text-muted-foreground">Create your first agent to get started</p>
            <Button asChild className="mt-4">
              <a href="/agents/new">
                <Plus className="mr-2 h-4 w-4" />
                Create Agent
              </a>
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          {agents.map((agent) => (
            <Card key={agent.id} className="flex flex-col">
              <CardHeader>
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <span className="text-3xl">{agent.icon || '🤖'}</span>
                    <div>
                      <CardTitle className="text-lg">{agent.name}</CardTitle>
                      <p className="text-sm text-muted-foreground">v{agent.version}</p>
                    </div>
                  </div>
                  <Badge variant="outline">{agent.category}</Badge>
                </div>
                <p className="text-sm text-muted-foreground mt-2 line-clamp-2">{agent.description}</p>
              </CardHeader>
              <CardContent className="flex-1 flex flex-col justify-between">
                <div className="flex flex-wrap gap-1">
                  {agent.tags?.slice(0, 3).map((tag: string) => (
                    <Badge key={tag} variant="secondary" className="text-xs">{tag}</Badge>
                  ))}
                </div>
                <div className="flex items-center gap-4 mt-4 pt-4 border-t">
                  <span className="text-sm text-muted-foreground">
                    {agent.downloads || 0} downloads
                  </span>
                  <span className="text-sm text-muted-foreground">
                    {agent.rating ? `${agent.rating} ⭐` : 'No ratings'}
                  </span>
                </div>
              </CardContent>
              <CardFooter className="flex gap-2">
                <Button variant="outline" size="sm" className="flex-1" asChild>
                  <a href={`/agents/${agent.id}`}>View</a>
                </Button>
                <Button variant="outline" size="sm" className="flex-1" asChild>
                  <a href={`/executions/new?agent=${agent.id}`}>
                    <Play className="mr-1.5 h-3.5 w-3.5" />
                    Run
                  </a>
                </Button>
                <Button variant="ghost" size="sm" asChild>
                  <a href={`/agents/${agent.id}/edit`}><Edit className="h-4 w-4" /></a>
                </Button>
                <Button variant="ghost" size="sm" className="text-destructive hover:text-destructive/80">
                  <Trash2 className="h-4 w-4" />
                </Button>
              </CardFooter>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}