# Publicar GRAFCET Connect

1. Cuando `web/` esté en GitHub, abre **Workers & Pages → Create application → Pages → Import an existing Git repository** en Cloudflare. Autoriza GitHub y elige `SrLaguarto/GRAFCET-Connect`. Selecciona como rama de producción la que contenga esta carpeta (`v2` si la publicas desde esta rama, o `main` si la integras allí antes). Deja la raíz en la del repositorio, elige **None** como framework, deja vacío el comando de compilación y pon `web` como directorio de salida. Guarda y comprueba el primer despliegue en `*.pages.dev`. [Documentación de Cloudflare Pages](https://developers.cloudflare.com/pages/framework-guides/deploy-anything/)
2. En el proyecto de Pages, entra en **Custom domains → Set up a domain** y añade `grafcetconnect.com`. El dominio raíz debe estar activo como zona DNS en la misma cuenta. Confirma el registro que propone Cloudflare y espera a que el dominio figure como activo. Comprueba la portada y el sitemap por HTTPS. [Dominios personalizados de Cloudflare Pages](https://developers.cloudflare.com/pages/configuration/custom-domains/)
3. En Google Search Console, añade la propiedad de dominio `grafcetconnect.com` y verifícala con el registro TXT que te indique Google. Abre **Sitemaps**, envía `https://grafcetconnect.com/sitemap.xml` y revisa el estado de lectura. [Informe de sitemaps de Google](https://support.google.com/webmasters/answer/7451001?hl=es)

## Añadir inglés

Crea `web/en/index.html` con `lang="en"`, contenido traducido y canonical `https://grafcetconnect.com/en/`. En ambas páginas declara los mismos enlaces `hreflang` recíprocos, `es` para la raíz, `en` para `/en/` y `x-default` para la raíz. Reutiliza `/estilos.css` y `/img/`, enlaza ambas versiones entre sí y añade la URL inglesa al sitemap. [Versiones localizadas en Google](https://developers.google.com/search/docs/specialty/international/localized-versions?hl=es)

Si sustituyes una captura publicada, cambia su nombre o añade un parámetro de versión (`?v=AAAAMMDDx`) y actualiza sus referencias para evitar que una caché (`/img/*` se sirve con `max-age=31536000`) conserve la versión anterior.
