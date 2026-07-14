# Illustrations (KAN-27)

`undraw_doctors.svg` is used on the login/landing page
(`frontend/src/pages/LoginPage.tsx`). Sourced from
[unDraw](https://undraw.co) ("Doctors" illustration by Katerina
Limpitsouni) - free for commercial and noncommercial use, no attribution
required ([license](https://undraw.co/license)). Per this repo's
`CLAUDE.md` guidance (Gemini's free tier has no image-generation quota),
illustrations for this project are sourced from free, permissively
licensed sets like unDraw/Storyset rather than AI-generated.

To swap in a different illustration, drop the new SVG/PNG here and update
the `import` in `LoginPage.tsx` accordingly - Vite bundles anything
imported from this folder automatically.
