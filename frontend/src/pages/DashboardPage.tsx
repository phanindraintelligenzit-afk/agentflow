import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Badge } from '@/components/ui/Badge'
import { LayoutDashboard, Package, Play, ArrowUpRight, TrendingUp, Clock } from 'lucide-react'
import { api } from '@/lib/api'

export function DashboardPage() {
  const { data: executions, isLoading } = useQuery({
    queryKey: ['executions', 'dashboard'],
    queryFn: () => api.getExecutions('', 1, 5),
  })

  const stats = [
    { name: 'Total Agents', value: '5', change: '+2', icon: Package, color: 'text-blue-500' },
    { name: 'Active Executions', value: executions?.items?.filter((e: any) => e.status === 'running').length || '0', change: '0', icon: Play, color: 'text-green-500' },
    { name: 'Completed Today', value: executions?.items?.filter((e: any) => e.status === 'completed').length || '0', change: '+12%', icon: TrendingUp, color: 'text-purple-500' },
    { name: 'Success Rate', value: '94%', change: '+2%', icon: ArrowUpRight, color: 'text-orange-500' },
  ]

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Dashboard</h1>
        <p className="text-muted-foreground">Overview of your agents and executions</p>
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => (
          <Card key={stat.name}>
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">{stat.name}</CardTitle>
              <stat.icon className={cn('h-4 w-4', stat.color)} />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">{stat.value}</div>
              <p className="text-xs text-muted-foreground">{stat.change} vs last week</p>
            </CardContent>
          </Card>
        ))}
      </div>

      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-7">
        <Card className="col-span-4">
          <CardHeader>
            <CardTitle>Recent Executions</CardTitle>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <div className="space-y-3">
                {[...Array(5)].map((_, i) => (
                  <div key={i} className="flex items-center justify-between p-3 animate-pulse">
                    <div className="h-4 bg-muted rounded w-1/4" />
                    <div className="h-4 bg-muted rounded w-1/6" />
                    <div className="h-4 bg-muted rounded w-1/6" />
                  </div>
                ))}
              </div>
            ) : executions?.items?.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                <LayoutDashboard className="mx-auto h-12 w-12 mb-4 opacity-50" />
                <p>No executions yet</p>
                <Button asChild className="mt-4">
                  <a href="/executions/new">Start your first execution</a>
                </Button>
              </div>
            ) : (
              <div className="space-y-3">
                {executions?.items?.map((execution: any) => (
                  <div key={execution.id} className="flex items-center justify-between p-3 hover:bg-accent rounded-lg transition-colors">
                    <div className="flex items-center gap-3">
                      <div className="p-2 rounded-full bg-primary/10">
                        <Play className="h-4 w-4 text-primary" />
                      </div>
                      <div>
                        <p className="font-medium text-sm">{execution.agent_id ? `Agent ${execution.agent_id.slice(0, 8)}` : 'Unknown Agent'}</p>
                        <p className="text-xs text-muted-foreground">{new Date(execution.started_at).toLocaleString()}</p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <Badge variant={
                        execution.status === 'completed' ? 'success' :
                        execution.status === 'running' ? 'default' :
                        execution.status === 'failed' ? 'destructive' :
                        'warning'
                      }>
                        {execution.status}
                      </Badge>
                      <Clock className="h-4 w-4 text-muted-foreground" />
                      <span className="text-sm text-muted-foreground">
                        {execution.completed_at 
                          ? `${Math.round((new Date(execution.completed_at).getTime() - new Date(execution.started_at).getTime()) / 1000)}s`
                          : 'Running...'
                        }
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="col-span-3">
          <CardHeader>
            <CardTitle>Quick Actions</CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <Button asChild className="w-full justify-start gap-3">
              <a href="/marketplace">
                <span className="p-2 rounded-full bg-primary/10">
                  <Store className="h-5 w-5 text-primary" />
                </span>
                <span>Browse Marketplace</span>
              </a>
            </Button>
            <Button asChild variant="outline" className="w-full justify-start gap-3">
              <a href="/agents/new">
                <span className="p-2 rounded-full bg-secondary">
                  <Plus className="h-5 w-5" />
                </span>
                <span>Create New Agent</span>
              </a>
            </Button>
            <Button asChild variant="outline" className="w-full justify-start gap-3">
              <a href="/templates">
                <span className="p-2 rounded-full bg-secondary">
                  <FileText className="h-5 w-5" />
                </span>
                <span>Use a Template</span>
              </a>
            </Button>
            <Button asChild variant="outline" className="w-full justify-start gap-3">
              <a href="/executions/new">
                <span className="p-2 rounded-full bg-secondary">
                  <Play className="h-5 w-5" />
                </span>
                <span>Run Execution</span>
              </a>
            </Button>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}

import { Store, Plus } from 'lucide-react'
import { cn } from '@/lib/utils'