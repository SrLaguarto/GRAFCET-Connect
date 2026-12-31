# Publicar GRAFCET Connect

1. Cuando `web/` esté en GitHub, abre **Workers & Pages → Create application → Pages → Import an existing Git repository** en Cloudflare. Autoriza GitHub y elige `SrLaguarto/GRAFCET-Connect`. Selecciona como rama de producción la que contenga esta carpeta (`v2` si la publicas desde esta rama, o `main` si la integras allí antes). Deja la raíz en la del repositorio, elige **None** como framework, deja vacío el comando de compilación y pon `web` como directorio de salida. Guarda y comprueba el primer despliegue en `*.pages.dev`. [Documentación de Cloudflare Pages](https://developers.cloudflare.com/pages/framework-guides/deploy-anything/)
2. En el proyecto de Pages, entra en **Custom domains → Set up a domain** y añade `grafcetconnect.com`. El dominio raíz debe estar activo como zona DNS en la misma cuenta. Confirma el registro que propone Cloudflare y espera a que el dominio figure como activo. Comprueba la portada y el sitemap por HTTPS. [Dominios personalizados de Cloudflare Pages](https://developers.cloudflare.com/pages/configuration/custom-domains/)
3. En Google Search Console, añade la propiedad de dominio `grafcetconnect.com` y verifícala con el registro TXT que te indique Google. Abre **Sitemaps**, envía `https://grafcetconnect.com/sitemap.xml` y revisa el estado de lectura. [Informe de sitemaps de Google](https://support.google.com/webmasters/answer/7451001?hl=es)

## Manual y mapa del sitio

La web no publica el manual: va dentro del programa (F1). `_redirects` lleva las direcciones antiguas `/guia/` a la portada y `sitemap.xml` solo lista las portadas.

## Caché de recursos

Si sustituyes una captura publicada, el CSS o el JS, cambia su nombre o actualiza el parámetro de versión (`?v=AAAAMMDDx`, actualmente `?v=20261231f` en las capturas) en `index.html` y `404.html` para evitar que una caché (`/img/*` se sirve con `max-age=31536000`) conserve la versión anterior.

## Idiomas de la portada

Hay ocho: español en la raíz y los demás en su carpeta. Cada portada usa las capturas de su idioma: `img/<idioma>/`, y las españolas en `img/`. `idioma.js` elige en la raíz según el navegador (catalán y similares, español; el resto, inglés) y respeta lo elegido a mano. La política de seguridad de `_headers` no permite código incrustado en el HTML.
