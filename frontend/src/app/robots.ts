import type { MetadataRoute } from 'next';
import { SITE_URL } from '@/app/config';

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      { userAgent: '*', allow: '/', disallow: ['/admin/', '/api/'] },
      { userAgent: 'Googlebot-Image', allow: ['/media/', '/static/'] },
    ],
    sitemap: `${SITE_URL}/sitemap.xml`,
  };
}
