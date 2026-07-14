import { useQuery } from '@tanstack/react-query'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card'
import { Button } from '@/components/ui/Button'
import { Input } from '@/components/ui/Input'
import { Badge } from '@/components/ui/Badge'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/Tabs'
import { Package, Plus, Search, Star, Download, Edit, Trash2, Play } from 'lucide-react'
import { api } from '@/lib/api'

export function MarketplacePage() {
  const { data: featured, isLoading: loadingFeatured } = useQuery({
    queryKey: ['marketplace-featured'],
    queryFn: () => api.getFeaturedAgents(),
  })
  
  const { data: categories } = useQuery({
    queryKey: ['marketplace-categories'],
    queryFn: () => api.getCategories(),
  })

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-3xl font-bold tracking-tight">Agent Marketplace</h1>
        <p className="text-muted-foreground">Discover and install pre-built AI agents for your workflows</p>
      </div>

      <Tabs defaultValue="featured" className="space-y-4">
        <TabsList>
          <TabsTrigger value="featured">Featured</TabsTrigger>
          <TabsTrigger value="popular">Popular</TabsTrigger>
          <TabsTrigger value="categories">Categories</TabsTrigger>
        </TabsList>

        <TabsContent value="featured">
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {loadingFeatured ? (
              [...Array(6)].map((_, i) => (
                <Card key={i} className="animate-pulse">
                  <CardContent className="pt-6">
                    <div className="h-32 bg-muted rounded-lg" />
                    <div className="mt-4 space-y-3">
                      <div className="h-4 bg-muted rounded w-3/4" />
                      <div className="h-4 bg-muted rounded w-1/2" />
                    </div>
                  </CardContent>
                </Card>
              ))
            ) : (featured || []).map((agent: any) => (
              <Card key={agent.id} className="flex flex-col hover:shadow-lg transition-shadow">
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <div className="flex items-center gap-3">
                      <div className="p-2 rounded-full bg-primary/10">
                        <span className="text-2xl">{agent.icon || '🤖'}</span>
                      </div>
                      <div>
                        <CardTitle className="text-lg">{agent.name}</CardTitle>
                        <p className="text-sm text-muted-foreground">v{agent.version}</p>
                      </div>
                    </div>
                    <Badge variant={agent.is_verified ? 'success' : 'secondary'} className="text-xs">
                      {agent.is_verified ? 'Verified' : 'Community'}
                    </Badge>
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
                    <span className="flex items-center gap-1 text-sm text-muted-foreground">
                      <Download className="h-3.5 w-3.5" />
                      {agent.downloads || 0}
                    </span>
                    <span className="flex items-center gap-1 text-sm text-muted-foreground">
                      <Star className="h-3.5 w-3.5 fill-yellow-400 text-yellow-400" />
                      {agent.rating || 0}
                    </span>
                  </div>
                </CardContent>
                <CardFooter className="flex gap-2">
                  <Button variant="outline" size="sm" className="flex-1" asChild>
                    <a href={`/marketplace/agents/${agent.id}`}>View Details</a>
                  </Button>
                  <Button size="sm" className="flex-1" asChild>
                    <a href={`/agents/new?template=${agent.slug}`}>
                      <Play className="mr-1.5 h-3.5 w-3.5" />
                      Install
                    </a>
                  </Button>
                </CardFooter>
              </Card>
            ))}
          </div>
        </TabsContent>

        <TabsContent value="popular">
          <p className="text-center text-muted-foreground py-8">Popular agents coming soon...</p>
        </TabsContent>

        <TabsContent value="categories">
          <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
            {categories?.map((cat: any) => (
              <Card key={cat.category} className="p-6 text-center hover:shadow-lg transition-shadow cursor-pointer" asChild>
                <a href={`/marketplace?category=${cat.category}`}>
                  <Package className="mx-auto h-12 w-12 text-primary mb-4" />
                  <h3 className="font-medium text-lg capitalize">{cat.category}</h3>
                  <p className="text-sm text-muted-foreground mt-1">{cat.count} agents</p>
                </a>
              </Card>
            ))}
          </div>
        </TabsContent>
      </Tabs>
    </div>
  )
}