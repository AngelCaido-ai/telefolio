/** @type {import('next').NextConfig} */
const nextConfig = {
  // Настройки для GitHub Pages (только для продакшена)
  ...(process.env.NODE_ENV === 'production' && process.env.GITHUB_PAGES === 'true' && {
    output: 'export',
    trailingSlash: true,
    basePath: '/telefolio',
    assetPrefix: '/telefolio/',
  }),
  // Отключаем Image Optimization для статического экспорта
  images: {
    unoptimized: true,
    domains: ['localhost'],
  },
}

module.exports = nextConfig
