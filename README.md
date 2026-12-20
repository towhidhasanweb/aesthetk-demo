# ShenfieldGP_v2
Doctors website Updated

## Service pages

### Edit the header and footer once

- Header and scrolling announcements: `service-pages/partials/header.html`
- Footer: `service-pages/partials/footer.html`
- Service dropdown links: `scripts/site_navigation.py`

Edit these source files, not the generated page copies. Push to GitHub and the existing deployment workflow automatically rebuilds every service, blog, legal and error page using the shared layout. To preview locally, run `python scripts/build_service_pages.py` first, then open the generated pages. No browser-side fetch or extra hosting is needed.

Clean URLs are served by real directory `index.html` files, including direct visits and refreshes on static hosting. Each generated HTML contains exactly one main page and one H1. Shared layout, styles and scripts are maintained in `service-pages/site-shell.html`. All page content, including the homepage, is maintained in `service-pages/*.html`, and URL/title/description/FAQ metadata is in `service-pages/routes.json`. The root `index.html` and URL directory files are generated; edit the templates rather than these outputs.

After changing the shared site or a service template, run:

```sh
python scripts/build_service_pages.py
```

GitHub Pages runs this build before deployment. For another host, stage a fresh public folder using `python scripts/prepare_site.py` and publish only `_site/`. This excludes source templates and draft article files. The staging command expects `_site/` not to exist (as on a fresh CI checkout).

## Blog

The blog lives at `/blog/`, with individual articles at `/blog/<slug>/`. It uses the same header, footer and theme as the service pages. Search, category filtering and loading more articles run in the browser; the full published list and article content remain in the HTML without JavaScript.

Create a draft:

```sh
python scripts/new_blog_post.py "Your article title" --category "Clinic news"
```

Edit the generated `content/blog/<slug>.html` using paragraphs, H2/H3 headings, lists and links. Edit its title, description, category, date, author and local image path in `content/blog/posts.json`. Keep `status` as `draft` while writing. Once the article is approved, set it to `published` and run:

```sh
python scripts/build_service_pages.py
```

Published posts appear newest first. The build creates article metadata, canonical and sharing tags, BlogPosting structured data, and sitemap entries automatically. Clinical articles and author attributions should be approved by the clinic before publication.

## GitHub Pages blog admin

After deploying this code once, open `https://shenfieldprivategp.com/admin/`. No additional hosting or database is needed.

1. In GitHub Settings → Developer settings → Personal access tokens → Fine-grained tokens, create an expiring token. Select only `towhidhasanweb/aesthetk-demo`, with **Contents: Read and write**. GitHub automatically supplies repository metadata access. Do not put the token into a file, commit, or chat.
2. Open `/admin/`, enter the repository and publishing branch (`main`, or `V2` if that is the branch you deploy), paste the token into the password field, and connect. Credentials are held only in this tab's memory; reload or Disconnect clears them.
3. Choose **New article**, enter title, summary, category, author and date. Upload a JPG/PNG/WebP cover up to 5 MB. Use the visual editor or HTML mode for the article body.
4. **Save draft** stores the source in GitHub but excludes it from the public website. Drafts are not private from people who can read the repository. **Publish article** or **Update article** saves one atomic commit containing the index, article and any uploaded image. GitHub Actions then rebuilds the blog and sitemap. The Deployment status link opens GitHub Actions; a save confirmation is not confirmation that deployment has completed.
5. To unpublish, open an article and choose **Save draft**. Delete removes the article and index entry, while preserving repository history and existing images. The editor rejects concurrent edits rather than overwriting another person's changes; reconnect and reopen the article if it reports a conflict.

The admin has no separate password database: GitHub controls write permissions. Visitors without a valid token cannot change the site. The admin loads no analytics or third-party JavaScript, sanitises article HTML, and never stores a token in browser storage. Branches requiring pull requests may reject direct publishing; use your repository's review process in that case. Keep the working copy up to date with `git pull` after editing through the admin.

Both `main` and the existing `V2` branch trigger deployment. Publish from one chosen branch consistently to avoid an older branch replacing a newer deployment.

## SEO implementation and remaining account actions

All public pages now have static title/description, one H1, non-www canonical, Open Graph tags, and MedicalClinic JSON-LD. The team page includes eight Physician records drawn from the visible team cards. FAQPage data is generated directly from each page's visible accordion answers, rather than the older separately maintained FAQ metadata. The clinic schema lists the available service pages and links to the existing CQC registration and Doctify profile. No review-star schema is emitted.

The homepage has source-visible stat numbers, a service directory, an address/service-area line, and the official Doctify average-carousel-rating widget supplied by the clinic. Container ID `09svhqjb` is used consistently by the iframe and the official auto-resize plugin. Reviews and ratings are loaded directly from Doctify in its darkNavy theme; no static rating/count or review-star schema is added. A direct profile link remains available if the widget cannot load. The earlier custom review quotations have been removed. Doctify is external embedded content and controls the information and requests within its widget. Profile: https://www.doctify.com/uk/practice/shenfield-private-gp.

Google Analytics uses basic consent mode. Google scripts are not requested before Accept, or after a saved rejection. Visitors can reopen Cookie settings in the footer, reject analytics and clear first-party GA cookies. Choices expire after 180 days. Only page views and booking, phone and email click event names are sent by our code; URLs omit query strings and fragments. No chat messages, form contents or contact values are sent in the custom events. Admin pages do not load Analytics. Analytics is disabled for file:// previews.

`sitemap.xml` includes the main, blog and five legal pages. `404.html` is the custom GitHub Pages error page and is noindex. Legacy hash bookmarks are redirected in the browser because fragments never reach the server; the real directory pages do not require an SPA catch-all rewrite. The build and unit tests check these outputs on every deployment.

Still requires the clinic/account owner:

- Deploy the updated files, then verify GA4 Realtime and mark `book_online_click` and `phone_click` as key events. Review Enhanced Measurement settings in GA4; those account settings are not configured by this repository.
- In Search Console, verify the `shenfieldprivategp.com` domain using Google's exact DNS TXT value and submit `https://shenfieldprivategp.com/sitemap.xml`. Existing HTML verification files are retained, but do not prove the Domain property is verified.
- At the host/edge or domain forwarding provider for aesthetk.com, create a permanent path/query-preserving redirect to the matching non-www shenfieldprivategp.com URL. Preserve email MX records. That domain is not controlled by this repository.
- Confirm HTTPS and www-to-non-www redirection in the domain's GitHub Pages/DNS setup, and run the external URL Inspection/Rich Results/PageSpeed checks after deployment.
- Confirm opening hours: the current Contact page says weekdays 08:00–16:00, while Doctify and the former chatbot say 08:00–18:00. The chatbot now links to Contact instead of repeating conflicting hours; hours and coordinates are omitted from schema until confirmed. Supply the approved Maps coordinates/Business Profile link and the current rating/count if they should be displayed.

No Chelmsford or coil/implant page has been added. Adult ADHD remains £1,875 and child ADHD remains £2,475 as instructed by the clinic. Google Business Profile, directory listings, and clinician-approved new medical articles remain clinic/editorial work, not completed through this code update.

## Service dropdowns and the blog directory

`site_navigation.py` defines four compact header dropdowns: Private GP, Women's Health, Mental Health, and Skin & Aesthetics. Parent labels navigate to the overview pages; desktop pointer/keyboard controls and mobile toggle buttons expose the service links. The same menu is built into legal pages without changing their footers.

The welcome blog article keeps its existing layout. Its Explore our services lists come from the same grouping, with a fallback for additional service routes. The `service_directory` flag on this article preserves the directory during admin edits and regenerates the links on every build.

Recurrent miscarriage and fertility now have individual enquiry pages, using the existing consultant descriptions and approved prices. They remain Coming soon; `coming_soon: true` keeps them out of the clinic's active offer catalogue. No new footer items were added and the blog stylesheet was left unchanged.

## Client updates: 11 December 2026

Location pages are now linked through the existing footer's “Serving in and around Essex” sentence. Essex, Shenfield, Brentwood, Chelmsford, Romford, Upminster and Billericay each link to their matching page. Location routes are marked `location_page: true`, keeping them out of dropdown service lists, the blog service directory and the clinic's active service catalogue. The generic GP appointments service link remains. Southend-on-Sea has been removed from the displayed catchment text and clinic schema. The latest request supersedes the earlier instruction not to create a Chelmsford page; each location page explicitly states that appointments take place at the existing Shenfield clinic.

The published Christmas and New Year Opening Hours 2026–2027 post uses the supplied poster unchanged and transcribes all 12 dates into an accessible table. The portrait poster uses `image_fit: contain`, so neither the full article image nor the listing thumbnail crops the timetable. These holiday dates do not change the separate regular-opening-hours confirmation still needed above. The admin preserves tables, captions, column/row scopes and date markup when editing the post.

Holiday update, 13 December 2026: the supplied revised poster replaces the article image. 2 January 2027 is now 09:30–13:00 in the text timetable. The top announcement strip links directly to the holiday blog article on all public pages.
