import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Badge } from '@/components/ui/Badge'
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/Select'
import { Play, Filter, Clock, CheckCircle, XCircle, AlertCircle, Pause, RotateCw } from 'lucide-react'
import { api } from '@/lib/api'
import { formatDistanceToNow } from 'date-fns'

const statusConfig = {
  completed: { icon: CheckCircle, color: 'text-green-500', bg: 'bg-green-100 dark:bg-green-900/30', variant: 'success' as const },
  running: { icon: RotateCw, color: 'text-blue-500', bg: 'bg-blue-100 dark:bg-blue-900/30', variant: 'default' as const },
  failed: { icon: XCircle, color: 'text-red-500', bg: 'bg-red-100 dark:bg-red-900/30', variant: 'destructive' as const },
  pending: { icon: Clock, color: 'text-yellow-500', bg: 'bg-yellow-100 dark:bg-yellow-900/30', variant: 'warning' as const },
  cancelled: { icon: AlertCircle, color: 'text-gray-500', bg: 'bg-gray-100 dark:bg-gray-900/30', variant: 'secondary' as const },
  awaiting_human: { icon: Pause, color: 'text-purple-500', bg: 'bg-purple-100 dark:bg-purple-900/30', variant: 'default' as const },
}

export function ExecutionsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['executions'],
    queryFn: () => api.getExecutions('', 1, 50),
  })

  const executions = data?.items || []

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Executions</h1>
          <p className="text-muted-foreground">Monitor and manage your agent executions</p>
        </div>
        <Button asChild>
          <a href="/executions/new">
            <Play className="mr-2 h-4 w-4" />
            New Execution
          </a>
        </Button>
      </div>

      <div className="flex flex-col gap-4 md:flex-row">
        <div className="relative flex-1 max-w-md">
          <Filter className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
          <Input placeholder="Search executions..." className="pl-10" />
        </div>
        <Select>
          <SelectTrigger className="w-[180px]">
            <SelectValue placeholder="All Status" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All Status</SelectItem>
            <SelectItem value="running">Running</SelectItem>
            <SelectItem value="completed">Completed</SelectItem>
            <SelectItem value="failed">Failed</SelectItem>
            <SelectItem value="pending">Pending</SelectItem>
            <SelectItem value="awaiting_human">Awaiting Human</SelectItem>
          </SelectContent>
        </Select>
      </div>

      {isLoading ? (
        <div className="space-y-4">
          {[...Array(5)].map((_, i) => (
            <Card key={i} className="animate-pulse">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div className="h-4 bg-muted rounded w-1/4" />
                  <div className="h-4 bg-muted rounded w-1/6" />
                  <div className="h-4 bg-muted rounded w-1/6" />
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      ) : executions.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <Play className="mx-auto h-12 w-12 text-muted-foreground" />
            <h3 className="mt-4 text-lg font-medium">No executions yet</h3>
            <p className="text-muted-foreground">Run your first agent execution to see it here</p>
            <Button asChild className="mt-4">
              <a href="/executions/new">Create Execution</a>
            </Button>
          </CardContent>
        </Card>
      ) : (
        <Card>
          <CardContent className="p-0">
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b">
                    <th className="p-4 text-left text-sm font-medium text-muted-foreground">Agent</th>
                    <th className="p-4 text-left text-sm font-medium text-muted-foreground">Status</th>
                    <th className="p-4 text-left text-sm font-medium text-muted-foreground">Started</th>
                    <th className="p-4 text-left text-sm font-medium text-muted-foreground">Duration</th>
                    <th className="p-4 text-left text-sm font-medium text-muted-foreground">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {executions.map((execution: any) => {
                    const config = statusConfig[execution.status as keyof typeof statusConfig] || statusConfig.pending
                    const Icon = config.icon
                    return (
                      <tr key={execution.id} className="border-b hover:bg-accent/50 transition-colors">
                        <td className="p-4">
                          <div>
                            <p className="font-medium text-sm">{execution.agent_id ? `Agent ${execution.agent_id.slice(0, 8)}` : 'Custom Execution'}</p>
                            <p className="text-xs text-muted-foreground">{execution.trace_id ? `Trace: ${execution.trace_id.slice(0, 12)}` : ''}</p>
                          </div>
                        </td>
                        <td className="p-4">
                          <Badge variant={config.variant} className="gap-1">
                            <Icon className={`h-3.5 w-3.5 ${config.color}`} />
                            {execution.status.charAt(0).toUpperCase() + execution.status.slice(1).replace('_', ' ')}
                          </Badge>
                        </td>
                        <td className="p-4 text-sm text-muted-foreground">
                          {new Date(execution.started_at).toLocaleString()}
                        </td>
                        <td className="p-4 text-sm text-muted-foreground">
                          {execution.completed_at 
                            ? formatDistanceToNow(new Date(execution.started_at), { end: new Date(execution.completed_at) })
                            : 'Running...'
                          }
                        </td>
                        <td className="p-4">
                          <div className="flex items-center gap-2">
                            <Button variant="ghost" size="sm" asChild>
                              <a href={`/executions/${execution.id}`}>
                                <Eye className="h-4 w-4" />
                              </a>
                            </Button>
                            {execution.status === 'failed' && (
                              <Button variant="ghost" size="sm" asChild>
                                <a href={`/executions/${execution.id}/retry`}>
                                  <RotateCw className="h-4 w-4" />
                                </a>
                              </Button>
                            )}
                          </div>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}