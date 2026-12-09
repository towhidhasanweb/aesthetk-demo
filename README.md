# ShenfieldGP_v2
Doctors website Updated

## Service pages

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
