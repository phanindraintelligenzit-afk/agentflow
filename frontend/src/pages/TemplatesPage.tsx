import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Badge } from '@/components/ui/Badge'
import { Input } from '@/components/ui/Input'
import { Package, Plus, Search, Filter, Sparkles } from 'lucide-react'
import { api } from '@/lib/api'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'

const CATEGORIES = [
  { value: 'finance', label: 'Finance', icon: '💰' },
  { value: 'telecom', label: 'Telecom', icon: '📱' },
  { value: 'automotive', label: 'Automotive', icon: '🚗' },
  { value: 'platform', label: 'Platform', icon: '🔄' },
  { value: 'hr', label: 'HR', icon: '👥' },
  { value: 'marketing', label: 'Marketing', icon: '📢' },
  { value: 'operations', label: 'Operations', icon: '⚙️' },
]

export function TemplatesPage() {
  const queryClient = useQueryClient()
  const { data: templates, isLoading } = useQuery({
    queryKey: ['templates'],
    queryFn: () => api.getTemplates(),
  })

  const { data: featuredTemplates } = useQuery({
    queryKey: ['templates', 'featured'],
    queryFn: () => api.getTemplates(undefined, true),
  })

  const installMutation = useMutation({
    mutationFn: (templateId: string) => api.instantiateTemplate(templateId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['agents'] })
    },
  })

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="text-3xl font-bold tracking-tight flex items-center gap-2">
            <Sparkles className="h-8 w-8 text-primary" />
            Agent Templates
          </h1>
          <p className="text-muted-foreground">Start with pre-built templates for common enterprise workflows</p>
        </div>
      </div>

      <Tabs defaultValue="all" className="space-y-4">
        <TabsList className="w-full grid grid-cols-2 md:grid-cols-4 gap-2">
          <TabsTrigger value="all" className="flex items-center justify-center gap-2">
            All Templates
          </TabsTrigger>
          <TabsTrigger value="featured" className="flex items-center justify-center gap-2">
            <Star className="h-4 w-4 fill-yellow-400 text-yellow-400" />
            Featured
          </TabsTrigger>
          <TabsTrigger value="finance" className="flex items-center justify-center gap-2">
            💰 Finance
          </TabsTrigger>
          <TabsTrigger value="telecom" className="flex items-center justify-center gap-2">
            📱 Telecom
          </TabsTrigger>
        </TabsList>

        <TabsContent value="all">
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {templates?.map((template: any) => (
              <TemplateCard key={template.id} template={template} onInstall={() => installMutation.mutate(template.id)} />
            ))}
          </div>
        </TabsContent>

        <TabsContent value="featured">
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {(featuredTemplates || []).map((template: any) => (
              <TemplateCard key={template.id} template={template} onInstall={() => installMutation.mutate(template.id)} featured />
            ))}
          </div>
        </TabsContent>

        {CATEGORIES.map(cat => (
          <TabsContent key={cat.value} value={cat.value}>
            <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
              {templates?.filter((t: any) => t.category === cat.value).map((template: any) => (
                <TemplateCard key={template.id} template={template} onInstall={() => installMutation.mutate(template.id)} />
              ))}
            </div>
          </TabsContent>
        ))}
      </Tabs>
    </div>
  )
}

function TemplateCard({ template, onInstall, featured = false }: { template: any; onInstall: () => void; featured?: boolean }) {
  return (
    <Card className={`flex flex-col ${featured ? 'ring-2 ring-primary/20' : ''}`}>
      <CardHeader>
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-full bg-primary/10">
              <span className="text-2xl">{template.icon || '📦'}</span>
            </div>
            <div>
              <CardTitle className="text-lg">{template.name}</CardTitle>
              <p className="text-sm text-muted-foreground">{template.category}</p>
            </div>
          </div>
          {featured && (
            <Badge variant="success" className="text-xs">
              <Star className="h-3 w-3 fill-yellow-400 text-yellow-400 mr-1" />
              Featured
            </Badge>
          )}
        </div>
        <p className="text-sm text-muted-foreground mt-2 line-clamp-2">{template.description}</p>
      </CardHeader>
      <CardContent className="flex-1 flex flex-col justify-between">
        <div className="flex flex-wrap gap-1">
          {template.tags?.slice(0, 3).map((tag: string) => (
            <Badge key={tag} variant="secondary" className="text-xs">{tag}</Badge>
          ))}
        </div>
        <div className="flex items-center gap-4 mt-4 pt-4 border-t">
          <Badge variant="outline" className="text-xs">{template.difficulty}</Badge>
          <Badge variant="outline" className="text-xs">{template.estimated_setup_time}</Badge>
        </div>
      </CardContent>
      <CardFooter className="flex gap-2">
        <Button variant="outline" size="sm" className="flex-1" asChild>
          <a href={`/templates/${template.id}`}>View Details</a>
        </Button>
        <Button size="sm" className="flex-1" onClick={onInstall} disabled={installMutation.isPending}>
          <Plus className="mr-1.5 h-3.5 w-3.5" />
          Install
        </Button>
      </CardFooter>
    </Card>
  )
}