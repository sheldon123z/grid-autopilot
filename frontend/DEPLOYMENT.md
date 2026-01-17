# Frontend Deployment Guide

This document describes the deployment process, CI/CD pipeline, and rollback procedures for the Grid AutoPilot frontend application.

## Table of Contents

- [Quick Start](#quick-start)
- [Build Configuration](#build-configuration)
- [CI/CD Pipeline](#cicd-pipeline)
- [Deployment Process](#deployment-process)
- [Rollback Procedures](#rollback-procedures)
- [Environment Configuration](#environment-configuration)
- [Monitoring & Health Checks](#monitoring--health-checks)

## Quick Start

### Local Build

```bash
# Install dependencies
npm ci

# Type check
npm run type-check

# Lint check
npm run lint

# Run tests with coverage
npm run test:coverage

# Build for production
npm run build

# Preview production build locally
npm run preview
```

### Automated Deployment

```bash
# Deploy to staging
./scripts/deploy.sh staging

# Deploy to production (with dry-run first)
./scripts/deploy.sh production --dry-run
./scripts/deploy.sh production

# Rollback deployment
./scripts/deploy.sh production --rollback
```

## Build Configuration

### Vite Build Optimizations

The production build includes several optimizations:

#### Code Splitting Strategy

```javascript
// Automatic chunk splitting by library:
- react: React core libraries
- ui: Radix UI component libraries
- three: 3D rendering libraries
- charts: ECharts & Recharts
- graph: AntV G6 graph library
- utils: State management & utilities
```

#### Build Performance Features

- **Tree-shaking**: Removes unused code
- **Minification**: Terser with console removal in production
- **Source maps**: Enabled for debugging production issues
- **Chunk size limit**: 500KB warning threshold
- **Dependency optimization**: Pre-bundled for faster dev startup

#### Production Build Output

```
dist/
├── index.html              # Entry HTML file
├── assets/
│   ├── index-[hash].js    # Main application bundle
│   ├── react-[hash].js    # React vendor chunk
│   ├── ui-[hash].js       # UI library chunk
│   ├── three-[hash].js    # 3D library chunk (lazy loaded)
│   ├── charts-[hash].js   # Chart library chunk
│   ├── graph-[hash].js    # Graph library chunk
│   └── utils-[hash].js    # Utilities chunk
└── models/                 # 3D model assets (if included)
```

## CI/CD Pipeline

### Workflow Triggers

The frontend CI/CD pipeline (`frontend-ci.yml`) is triggered by:

- **Push** to `main` or `develop` branches (affecting frontend files)
- **Pull requests** to `main` or `develop` branches
- **Manual workflow dispatch**

### Pipeline Stages

#### 1. Quality Gate (runs on all triggers)

```yaml
Steps:
✓ Type check (TypeScript strict mode)
✓ Lint check (ESLint with strict rules)
✓ Unit tests with coverage (80% threshold)
✓ Upload coverage to Codecov
```

**Quality Standards:**
- TypeScript strict mode enabled
- No TypeScript errors allowed
- ESLint errors must be fixed
- Test coverage: ≥80% lines, ≥80% functions, ≥75% branches

#### 2. Security Scan (pull requests only)

```yaml
Steps:
✓ npm audit (high+ severity)
✓ Trivy vulnerability scanner
✓ Upload results to GitHub Security
```

#### 3. Build & Validate

```yaml
Steps:
✓ Install dependencies
✓ Build production bundle
✓ Check build output size
✓ Upload build artifacts
```

#### 4. Performance Analysis (pull requests only)

```yaml
Steps:
✓ Analyze bundle sizes
✓ Check for chunks >500KB
✓ Report in PR comments
```

#### 5. Deploy Preview (pull requests only)

- Comments on PR with build status
- Artifacts available for download
- Can be used for manual preview deployment

#### 6. Deploy (main/develop only)

- **develop branch** → staging environment
- **main branch** → production environment
- Includes deployment summary

### Coverage Thresholds

The pipeline enforces the following coverage requirements:

```javascript
{
  lines: 80%,
  functions: 80%,
  branches: 75%,
  statements: 80%
}
```

## Deployment Process

### Automated Deployment Script

The `scripts/deploy.sh` script provides automated deployment with safety checks:

#### Features

- ✅ Pre-deployment validation
- ✅ Automatic backup creation
- ✅ Dry-run mode for testing
- ✅ Health check verification
- ✅ Rollback capability

#### Usage Examples

```bash
# 1. Dry run (test deployment without executing)
./scripts/deploy.sh staging --dry-run

# 2. Deploy to staging
./scripts/deploy.sh staging

# 3. Deploy to production (recommended workflow)
./scripts/deploy.sh production --dry-run   # Test first
./scripts/deploy.sh production             # Then deploy

# 4. Skip health checks (not recommended)
./scripts/deploy.sh staging --skip-health-check

# 5. Rollback to previous version
./scripts/deploy.sh production --rollback
```

### Manual Deployment Steps

If you need to deploy manually:

```bash
# 1. Build the application
cd frontend
npm ci
npm run build

# 2. Verify build output
ls -lah dist/
du -sh dist/

# 3. Deploy based on your infrastructure:

# Example: Static hosting via rsync
rsync -avz --delete dist/ user@server:/var/www/html/

# Example: AWS S3 + CloudFront
aws s3 sync dist/ s3://your-bucket/ --delete
aws cloudfront create-invalidation --distribution-id ID --paths "/*"

# Example: Docker container
docker build -t frontend:latest .
docker push registry.example.com/frontend:latest

# Example: Kubernetes
kubectl set image deployment/frontend frontend=registry.example.com/frontend:latest
kubectl rollout status deployment/frontend
```

## Rollback Procedures

### Quick Rollback

```bash
# Rollback to previous deployment
./scripts/deploy.sh production --rollback
```

### Manual Rollback Process

If automated rollback fails:

#### 1. Identify Previous Good Version

```bash
# Check deployment history
ls -lht frontend/.deployments/

# View backup metadata
cat frontend/.deployments/production_20260117_120000.json
```

#### 2. Restore from Backup

The backup metadata contains:
- Git commit hash
- Git branch
- Timestamp
- Deployed by user

```bash
# Checkout the previous version
git checkout <commit-hash>

# Rebuild and deploy
cd frontend
npm ci
npm run build
./scripts/deploy.sh production
```

#### 3. Kubernetes Rollback (if using K8s)

```bash
# Rollback to previous revision
kubectl rollout undo deployment/frontend

# Rollback to specific revision
kubectl rollout history deployment/frontend
kubectl rollout undo deployment/frontend --to-revision=<revision-number>

# Verify rollback
kubectl rollout status deployment/frontend
```

### Rollback Validation Checklist

After rollback:

- [ ] Application loads correctly
- [ ] Critical features work
- [ ] API connectivity is functional
- [ ] No console errors in browser
- [ ] Health check endpoints return 200
- [ ] Monitor error rates for 15 minutes

## Environment Configuration

### Environment Variables

Create `.env` files for each environment:

```bash
# .env.staging
VITE_API_BASE_URL=https://api-staging.example.com
VITE_WS_URL=wss://api-staging.example.com/ws
VITE_ENVIRONMENT=staging

# .env.production
VITE_API_BASE_URL=https://api.example.com
VITE_WS_URL=wss://api.example.com/ws
VITE_ENVIRONMENT=production
```

### Build-time Configuration

Environment-specific builds:

```bash
# Staging build
npm run build -- --mode staging

# Production build
npm run build -- --mode production
```

### Runtime Configuration

For runtime configuration changes without rebuilding:

```javascript
// public/config.js
window.APP_CONFIG = {
  apiBaseUrl: 'https://api.example.com',
  wsUrl: 'wss://api.example.com/ws',
  environment: 'production'
}
```

## Monitoring & Health Checks

### Health Check Endpoints

Implement these health check endpoints:

```typescript
// Health check URLs to monitor
const HEALTH_CHECKS = [
  '/health',           // Basic health check
  '/api/v1/health',   // Backend API health
  '/api/v1/chat',     // Chat service health
]
```

### Post-Deployment Verification

After deployment, verify:

```bash
# 1. Check if application loads
curl -I https://your-domain.com

# 2. Check API connectivity
curl https://your-domain.com/api/v1/health

# 3. Check for JavaScript errors (use browser dev tools)
# Open: https://your-domain.com
# Check Console for errors

# 4. Run smoke tests
npm run test:e2e
```

### Monitoring Dashboards

Set up monitoring for:

1. **Application Metrics**
   - Page load time
   - Time to interactive
   - First contentful paint
   - Largest contentful paint

2. **Error Tracking**
   - JavaScript errors
   - Failed API calls
   - Network errors

3. **User Metrics**
   - Active users
   - Session duration
   - Feature usage

4. **Performance Metrics**
   - API response times
   - Bundle sizes
   - Cache hit rates

### Alerting Rules

Configure alerts for:

- Error rate > 5%
- Page load time > 3 seconds
- Failed deployments
- Health check failures

## Best Practices

### Pre-Deployment Checklist

- [ ] All tests passing locally
- [ ] No TypeScript errors
- [ ] No ESLint errors
- [ ] Coverage thresholds met
- [ ] Build succeeds locally
- [ ] Changes reviewed and approved
- [ ] Staging environment tested
- [ ] Rollback plan documented

### Zero-Downtime Deployment

For production deployments:

1. Deploy to staging first
2. Run full test suite on staging
3. Use blue-green or canary deployment
4. Monitor error rates closely
5. Keep previous version ready for rollback

### Security Considerations

- ✓ No secrets in frontend code
- ✓ Environment variables for config
- ✓ HTTPS only in production
- ✓ Content Security Policy headers
- ✓ Regular dependency updates
- ✓ Security audit before major releases

## Troubleshooting

### Build Failures

```bash
# Clear cache and reinstall
rm -rf node_modules package-lock.json
npm install

# Clear Vite cache
rm -rf node_modules/.vite

# Try building again
npm run build
```

### Deployment Failures

Check the following:

1. Build artifacts exist: `ls -lah dist/`
2. Deployment credentials are valid
3. Target server is accessible
4. Sufficient disk space
5. No file permission issues

### Performance Issues Post-Deployment

1. Check bundle sizes: `npm run build:analyze`
2. Verify CDN is serving assets
3. Check for unminified code
4. Verify compression is enabled (gzip/brotli)
5. Check for memory leaks in browser dev tools

## Additional Resources

- [Vite Build Optimization Guide](https://vitejs.dev/guide/build.html)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [TypeScript Handbook](https://www.typescriptlang.org/docs/)
- [React Performance Optimization](https://react.dev/learn/render-and-commit)
