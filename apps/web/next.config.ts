import type { NextConfig } from 'next';

const nextConfig: NextConfig = {
  output: process.env.NEXT_OUTPUT_STANDALONE === 'true' ? 'standalone' : undefined,
  transpilePackages: ['@techaura/types', '@techaura/config', '@techaura/ui', '@techaura/ai-sdk'],
  poweredByHeader: false,
};

export default nextConfig;
