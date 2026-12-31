# sarkhelritesh.github.io

Personal website of Ritesh Sarkhel. GitHub Pages builds it with Jekyll on every push; no plugins or build steps are needed.

| To change | Edit |
| --- | --- |
| Sidebar details, links, top menu | `_config.yml` |
| Home page | `index.md` |
| Publications | `_data/publications.yml` (newest first) |
| Courses | `_data/courses.yml` (newest first) |
| Software | `_data/software.yml` (newest first) |
| Service | `_data/service.yml` (newest first) |
| News | `_data/news.yml` (newest first) |
| Blogs | `_data/blogs.yml` (newest first) |
| Rufus and Alexa+ pages | `rufus.md`, `alexa-plus.md`; their links are in `_data/products.yml` |
| Syllabus pages | the files in `syllabi/` |
| Course schedules | `_data/advanced_ml_schedule.yml`, `_data/agentic_ai_schedule.yml` |
| Papers under the topics | the `reading` lines in `_data/advanced_ml_schedule.yml` |
| Holidays and festivals on the schedules | `_data/holidays.yml`, `_data/fests.yml` |
| Course slides | open the syllabus page with `#upload` at the end of its address, or add files to `slides/<course>/<week>/` |
| Projects, talks | the `.md` file with that name. For a dated entry, put the date on one line and `: ` plus the text on the next |
| Visitor statistics | `google_analytics` and `microsoft_clarity` in `_config.yml` |
| Photo | `assets/img/ritesh-sarkhel.jpg` (square, 800 px or larger), with 300 px and 450 px copies named `-300.jpg` and `-450.jpg` for the side panel |
| Home page illustration | `assets/img/illustration*.svg` (light, dark, and phone versions of each; the `-still` files are made from them for the Pause button) |
| Favicon | `assets/img/favicon.svg`, `favicon.ico`, `assets/img/apple-touch-icon.png` |
| Colors and layout | `_includes/style.css` (placed inside every page, so it shows sooner) |

## Tests

`tests/` opens every page in a real browser at 17 screen sizes, in light and dark themes, and checks what visitors do: the menu, contact links, papers, courses, software and blogs. The course schedules are checked at every size as visitors see them, with the upload links showing and with sample slides. It also checks accessibility (WCAG 2.2 AA, plus the stricter AAA contrast): keyboard use, text at twice the normal size, wider letter spacing, high-contrast mode and more. GitHub runs it on every push. To run it yourself:

```
pip install -r tests/requirements.txt
playwright install chromium
jekyll build
pytest tests -n auto
```

Icons: Font Awesome Free (CC BY 4.0). Favicon letter: Orbitron (SIL Open Font License).

After changing the favicon, raise the `?v=` number on its links in `_layouts/page.html` so browsers fetch the new one.

`ce0e1534e96aabeea8409e3fa5b6dd3b.txt` proves ownership to IndexNow, which tells Bing and other search engines about changes. Keep it.
