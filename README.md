# ShenfieldGP_v2
Doctors website Updated

## Service pages

Clean URLs are served by real directory `index.html` files, including direct visits and refreshes on static hosting. The existing main pages and shared navigation remain in the root `index.html`. Individual service content is in `service-pages/*.html`, and URL/title/description/FAQ metadata is in `service-pages/routes.json`.

After changing the shared site or a service template, run:

```sh
python scripts/build_service_pages.py
```

GitHub Pages runs this build before deployment. Publish the generated URL directories together with the root files and assets when deploying elsewhere.
