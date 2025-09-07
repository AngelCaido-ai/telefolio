/** @type {import('next').NextConfig} */
const nextConfig = {
  experimental: {
    appDir: true,
  },
  images: {
    domains: ['localhost'],
  },
  // Настройки для GitHub Pages
  output: 'export',
  trailingSlash: true,
  basePath: process.env.NODE_ENV === 'production' ? '/telefolio' : '',
  assetPrefix: process.env.NODE_ENV === 'production' ? '/telefolio/' : '',
  // Отключаем Image Optimization для статического экспорта
  images: {
    unoptimized: true,
  },
}

module.exports = nextConfig
