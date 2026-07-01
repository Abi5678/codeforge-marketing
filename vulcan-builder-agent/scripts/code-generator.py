"""
Code Generator for Vulcan Builder Agent
Generates production-ready code from OpenAPI specifications.
Version: 1.0.0
"""

import yaml
import os
from typing import Dict, List, Any
from pathlib import Path


class CodeGenerator:
    """Generate code from OpenAPI specifications."""
    
    def __init__(self, project_root: str):
        self.project_root = Path(project_root)
        self.templates_dir = Path(__file__).parent.parent / "templates"
    
    def load_openapi(self, spec_path: str) -> Dict[str, Any]:
        """Load and parse OpenAPI specification."""
        with open(spec_path, 'r') as f:
            return yaml.safe_load(f)
    
    def generate_backend(self, spec: Dict[str, Any]) -> Dict[str, str]:
        """Generate backend code (Express.js or FastAPI)."""
        generated = {}
        
        # Generate routes
        for path, methods in spec['paths'].items():
            for method, details in methods.items():
                route_file = self._generate_route(path, method, details)
                generated[route_file['name']] = route_file['content']
        
        # Generate service layer
        for tag in spec.get('tags', []):
            service_file = self._generate_service(tag['name'])
            generated[service_file['name']] = service_file['content']
        
        return generated
    
    def _generate_route(self, path: str, method: str, details: Dict[str, Any]) -> Dict[str, str]:
        """Generate Express.js route handler."""
        resource_name = path.split('/')[1]
        
        # Skip auth endpoints (handled separately)
        if resource_name == 'auth':
            return {'name': '', 'content': ''}
        
        resource_class = resource_name.title().replace('_', '')
        resource_lower = resource_name.lower().replace('-', '_')
        
        template = """import { Router, Request, Response, NextFunction } from 'express';
import { authenticate } from '../middleware/auth.middleware';
import { validateRequest } from '../middleware/validation.middleware';
import { {RESOURCE}Service } from '../services/{resource}.service';
import { 
  Create{RESOURCE}Schema, 
  Update{RESOURCE}Schema,
  List{RESOURCE}Schema 
} from '../schemas/{resource}.schema';
import { AppError } from '../utils/errors';

const router = Router();
const {resource}Service = new {RESOURCE}Service();

// GET /{path}
router.get(
  '/{path}',
  authenticate,
  validateRequest(List{RESOURCE}Schema, 'query'),
  async (req: Request, res: Response, next: NextFunction) => {{
    try {{
      const {{ limit, offset, status, sortBy, sortOrder }} = req.query;
      
      const [items, total] = await Promise.all([
        {resource}Service.findAll({{
          limit: Number(limit),
          offset: Number(offset),
          filters: {{ status }},
          sorting: {{ field: sortBy, order: sortOrder as 'asc' | 'desc' }},
          userId: req.user.id
        }}),
        {resource}Service.count({{ filters: {{ status }}, userId: req.user.id }})
      ]);

      res.json({{
        success: true,
        data: items,
        pagination: {{
          limit: Number(limit),
          offset: Number(offset),
          total,
          hasMore: offset + limit < total
        }}
      }});
    }} catch (error) {{
      next(error);
    }}
  }}
);

// GET /{path}/:id
router.get(
  '/:id',
  authenticate,
  async (req: Request, res: Response, next: NextFunction) => {{
    try {{
      const item = await {resource}Service.findById(req.params.id, req.user.id);
      
      if (!item) {{
        throw new AppError('NOT_FOUND', '{RESOURCE} not found', 404);
      }}

      res.json({{ success: true, data: item }});
    }} catch (error) {{
      next(error);
    }}
  }}
);

// POST /{path}
router.post(
  '/',
  authenticate,
  validateRequest(Create{RESOURCE}Schema, 'body'),
  async (req: Request, res: Response, next: NextFunction) => {{
    try {{
      const item = await {resource}Service.create({{
        ...req.body,
        userId: req.user.id
      }});

      res.status(201).json({{ success: true, data: item }});
    }} catch (error) {{
      next(error);
    }}
  }}
);

// PUT /{path}/:id
router.put(
  '/:id',
  authenticate,
  validateRequest(Update{RESOURCE}Schema, 'body'),
  async (req: Request, res: Response, next: NextFunction) => {{
    try {{
      const item = await {resource}Service.update(
        req.params.id,
        req.body,
        req.user.id
      );

      if (!item) {{
        throw new AppError('NOT_FOUND', '{RESOURCE} not found', 404);
      }}

      res.json({{ success: true, data: item }});
    }} catch (error) {{
      next(error);
    }}
  }}
);

// DELETE /{path}/:id
router.delete(
  '/:id',
  authenticate,
  async (req: Request, res: Response, next: NextFunction) => {{
    try {{
      const deleted = await {resource}Service.delete(req.params.id, req.user.id);

      if (!deleted) {{
        throw new AppError('NOT_FOUND', '{RESOURCE} not found', 404);
      }}

      res.status(204).send();
    }} catch (error) {{
      next(error);
    }}
  }}
);

export {{ router as {resource}Routes }};
""".strip()
        
        route = template.format(
            RESOURCE=resource_class,
            resource=resource_lower,
            path=resource_lower
        )
        
        return {
            'name': f'src/routes/{resource_lower}.routes.ts',
            'content': route
        }
    
    def _generate_service(self, service_name: str) -> Dict[str, str]:
        """Generate service layer with business logic."""
        
        # Skip auth service (handled separately)
        if service_name.lower() == 'authentication':
            return {'name': '', 'content': ''}
        
        resource = service_name.lower().replace(' ', '_').replace('-', '_')
        resource_capital = service_name.title().replace(' ', '').replace('-', '')
        
        template = """import { {RESOURCE}Repository } from '../repositories/{resource}.repository';
import { CacheService } from './cache.service';
import { Create{RESOURCE}DTO, Update{RESOURCE}DTO } from '../dto/{resource}.dto';
import { AppError } from '../utils/errors';
import { logger } from '../utils/logger';

export class {RESOURCE}Service {{
  private repository: {RESOURCE}Repository;
  private cache: CacheService;
  private readonly CACHE_TTL = 300; // 5 minutes

  constructor() {{
    this.repository = new {RESOURCE}Repository();
    this.cache = new CacheService();
  }}

  async findAll(params: {{
    limit: number;
    offset: number;
    filters?: Record<string, any>;
    sorting?: {{ field: string; order: 'asc' | 'desc' }};
    userId: string;
  }}): Promise<any[]> {{
    const cacheKey = `{resource}:list:${{JSON.stringify(params)}}`;
    
    const cached = await this.cache.get(cacheKey);
    if (cached) {{
      logger.debug('Cache hit', {{ cacheKey }});
      return JSON.parse(cached);
    }}

    logger.info('Fetching {resource} list', {{ params }});
    const results = await this.repository.findAll(params);
    
    await this.cache.set(cacheKey, JSON.stringify(results), this.CACHE_TTL);
    
    return results;
  }}

  async findById(id: string, userId: string): Promise<any | null> {{
    const cacheKey = `{resource}:${{id}}`;
    
    const cached = await this.cache.get(cacheKey);
    if (cached) {{
      return JSON.parse(cached);
    }}

    const item = await this.repository.findById(id, userId);
    
    if (item) {{
      await this.cache.set(cacheKey, JSON.stringify(item), this.CACHE_TTL);
    }}
    
    return item;
  }}

  async create(data: Create{RESOURCE}DTO): Promise<any> {{
    if (data.name) {{
      const existing = await this.repository.findByName(data.name, data.userId);
      if (existing) {{
        throw new AppError('DUPLICATE', '{resource} with this name already exists', 409);
      }}
    }}

    logger.info('Creating {resource}', {{ userId: data.userId, name: data.name }});
    const item = await this.repository.create(data);
    
    await this.cache.invalidatePattern(`{resource}:list:*`);
    
    return item;
  }}

  async update(id: string, data: Update{RESOURCE}DTO, userId: string): Promise<any> {{
    const existing = await this.repository.findById(id, userId);
    if (!existing) {{
      throw new AppError('NOT_FOUND', '{resource} not found', 404);
    }}

    if (data.name && data.name !== existing.name) {{
      const duplicate = await this.repository.findByName(data.name, userId);
      if (duplicate && duplicate.id !== id) {{
        throw new AppError('DUPLICATE', '{resource} with this name already exists', 409);
      }}
    }}

    logger.info('Updating {resource}', {{ id, userId }});
    const updated = await this.repository.update(id, data, userId);
    
    await this.cache.invalidatePattern(`{resource}:${{id}}`);
    await this.cache.invalidatePattern(`{resource}:list:*`);
    
    return updated;
  }}

  async delete(id: string, userId: string): Promise<boolean> {{
    const existing = await this.repository.findById(id, userId);
    if (!existing) {{
      return false;
    }}

    logger.info('Deleting {resource}', {{ id, userId }});
    const deleted = await this.repository.delete(id, userId);
    
    await this.cache.invalidatePattern(`{resource}:${{id}}`);
    await this.cache.invalidatePattern(`{resource}:list:*`);
    
    return deleted;
  }}

  async count(params: {{ filters?: Record<string, any>; userId: string }}): Promise<number> {{
    const cacheKey = `{resource}:count:${{JSON.stringify(params)}}`;
    
    const cached = await this.cache.get(cacheKey);
    if (cached) {{
      return Number(cached);
    }}

    const count = await this.repository.count(params);
    await this.cache.set(cacheKey, count.toString(), this.CACHE_TTL);
    
    return count;
  }}
}}
""".strip()
        
        service = template.format(
            RESOURCE=resource_capital,
            resource=resource
        )
        
        return {
            'name': f'src/services/{resource}.service.ts',
            'content': service
        }
    
    def generate_frontend(self, spec: Dict[str, Any]) -> Dict[str, str]:
        """Generate React components from OpenAPI spec."""
        generated = {}
        
        for tag in spec.get('tags', []):
            if tag['name'].lower() != 'authentication':
                component = self._generate_component(tag['name'])
                generated[component['name']] = component['content']
        
        return generated
    
    def _generate_component(self, resource_name: str) -> Dict[str, str]:
        """Generate React component for resource list."""
        resource = resource_name.lower().replace(' ', '_').replace('-', '_')
        resource_capital = resource_name.title().replace(' ', '').replace('-', '')
        
        template = """'use client';

import React, {{ useState }} from 'react';
import {{ useQuery, useMutation, useQueryClient }} from '@tanstack/react-query';
import {{ {RESOURCE}API }} from '@/api/{resource}.api';
import {{ {RESOURCE}Card }} from './{RESOURCE}Card';
import {{ Pagination }} from './shared/Pagination';
import {{ Create{RESOURCE}Modal }} from './{RESOURCE}CreateModal';
import {{ toast }} from 'react-hot-toast';
import {{ Loader2, Plus }} from 'lucide-react';

interface {RESOURCE}ListProps {{
  initialStatus?: string;
}}

export function {RESOURCE}List({{ initialStatus }}: {RESOURCE}ListProps) {{
  const queryClient = useQueryClient();
  const [page, setPage] = useState(1);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const ITEMS_PER_PAGE = 20;

  const {{ data, isLoading, isError, error }} = useQuery({{
    queryKey: ['{resource}', 'list', page, initialStatus],
    queryFn: () => {RESOURCE}API.list({{
      limit: ITEMS_PER_PAGE,
      offset: (page - 1) * ITEMS_PER_PAGE,
      status: initialStatus
    }}),
    staleTime: 5 * 60 * 1000,
  }});

  const deleteMutation = useMutation({{
    mutationFn: (id: string) => {RESOURCE}API.delete(id),
    onSuccess: () => {{
      queryClient.invalidateQueries({{ queryKey: ['{resource}', 'list'] }});
      toast.success('{RESOURCE} deleted successfully');
    }},
    onError: (error: any) => {{
      toast.error(error.message || 'Failed to delete {RESOURCE}');
    }}
  }});

  const handleDelete = (id: string) => {{
    if (confirm('Are you sure you want to delete this {RESOURCE}?')) {{
      deleteMutation.mutate(id);
    }}
  }};

  if (isLoading) {{
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="h-12 w-12 animate-spin text-blue-600" />
      </div>
    );
  }}

  if (isError) {{
    return (
      <div className="text-center py-12">
        <p className="text-red-600 font-medium">Error loading {RESOURCE}s</p>
        <p className="text-sm text-gray-500 mt-2">{{error?.message}}</p>
        <button
          onClick={() => queryClient.invalidateQueries({{ queryKey: ['{resource}', 'list'] }})}}
          className="mt-4 px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition"
        >
          Retry
        </button>
      </div>
    );
  }}

  const resources = data?.data || [];
  const pagination = data?.pagination;

  return (
    <div className="container mx-auto px-4 py-8">
      <div className="flex justify-between items-center mb-8">
        <div>
          <h1 className="text-3xl font-bold text-gray-900">{RESOURCE}s</h1>
          <p className="text-gray-500 mt-1">
            {{pagination?.total || 0}} total {{pagination?.total === 1 ? 'item' : 'items'}}
          </p>
        </div>
        <button
          onClick={() => setShowCreateModal(true)}}
          className="inline-flex items-center gap-2 px-6 py-3 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 transition-colors shadow-sm"
        >
          <Plus className="h-5 w-5" />
          Create {RESOURCE}
        </button>
      </div>

      {{resources.length === 0 ? (
        <div className="text-center py-16 bg-gray-50 rounded-xl border-2 border-dashed border-gray-200">
          <p className="text-gray-500 text-lg font-medium">No {resource} found</p>
          <p className="text-sm text-gray-400 mt-2">Create your first one to get started</p>
          <button
            onClick={() => setShowCreateModal(true)}}
            className="mt-6 px-6 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 transition"
          >
            Create {RESOURCE}
          </button>
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {{resources.map((resource: any) => (
              <{RESOURCE}Card
                key={{resource.id}}
                resource={{resource}}
                onDelete={{() => handleDelete(resource.id)}}
              />
            ))}}
          </div>

          {{pagination && pagination.total > ITEMS_PER_PAGE && (
            <div className="mt-8">
              <Pagination
                currentPage={{page}}
                totalPages={{Math.ceil(pagination.total / ITEMS_PER_PAGE)}}
                onPageChange={{setPage}}
                hasMore={{pagination.hasMore}}
              />
            </div>
          )}}
        </>
      )}}

      <Create{RESOURCE}Modal
        isOpen={{showCreateModal}}
        onClose={{() => setShowCreateModal(false)}}
        onSuccess={{() => {{
          queryClient.invalidateQueries({{ queryKey: ['{resource}', 'list'] }});
          setShowCreateModal(false);
          toast.success('{RESOURCE} created successfully');
        }}}}
      />
    </div>
  );
}}
""".strip()
        
        component = template.format(
            RESOURCE=resource_capital,
            resource=resource
        )
        
        return {
            'name': f'frontend/src/components/{resource_capital}List.tsx',
            'content': component
        }


# Example usage
if __name__ == "__main__":
    generator = CodeGenerator("/tmp/test-project")
    
    # Load OpenAPI spec
    spec = generator.load_openapi("/tmp/test-project/api-spec.yaml")
    
    # Generate backend
    backend_code = generator.generate_backend(spec)
    print(f"Generated {len(backend_code)} backend files:")
    for filename in backend_code.keys():
        print(f"  ✅ {filename}")
    
    # Generate frontend
    frontend_code = generator.generate_frontend(spec)
    print(f"\nGenerated {len(frontend_code)} frontend components:")
    for filename in frontend_code.keys():
        print(f"  ✅ {filename}")