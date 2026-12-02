# Third Hand AI reel: "One Page Per Service" (architect's blueprints)

Topic: give each main service its own page. An example electrician (Ortiz Electric) lists every job in one paragraph on a single Services page. A customer searching for an EV charger lands on a wall of text and backs out. The blueprint redraws the site with a page for each main service: what the job is, the area served, photos of that job, a typical timeline, and one button to get a quote.

Style: architect's blueprints. Blue grid paper with white technical line drawings, wireframes, a site-plan diagram, dimension arrows, red revision clouds, numbered callouts and a north arrow. Top: navy title plate ("One page per service" plus the sheet name), a sheet counter (1/7 to 7/7), a compass tile drawing a circle, and a scale ruler whose ticks scroll with a sliding red cursor. Bottom: green drafting mat where a pencil draws a dimension line, a set square slides along a parallel rule, and a compass draws a full circle. Every story frame has a title block in the corner (Ortiz Electric (example), sheet number, status), which gets stamped APPROVED on sheet 6. CTA on deep blueprint blue.

Video: 1080x1920, 24.0 s, 7 scenes. Music version has a calm electric piano groove plus pencil scribbles when lines draw, typing clicks, taps, a page swoosh, plinks for numbered notes and timeline steps, a notification ding, a rubber-stamp thud and a CTA chime. Silent version for adding a trending sound.

Ortiz Electric, Marco, the customer, the service area and the request are examples, labeled "(example)" on screen. No stats, prices or testimonials. Nothing here claims a specific Third Hand AI service or result; the CTA only invites a DM.

## Frames

| # | Time | Sheet | On-screen caption | Voiceover |
|---|------|-------|-------------------|-----------|
| 1 | 0.0-3.2 | Cover sheet | IS YOUR SERVICES PAGE HIDING HALF YOUR WORK? Wireframe of a /services page with a revision cloud around one block of text. Marco: "We do all of it!" | Your Services page might be hiding half your business. |
| 2 | 3.2-6.6 | Existing: Services page | Marco's site crams every job into one paragraph. Paragraph types out (panel upgrades, EV chargers, lighting, generators, rewiring, ceiling fans, outlets, inspections, smoke detectors, surge protection, hot tub wiring and more). 11 JOBS, 1 PARAGRAPH. No job photos, No service area, No quote button. | Here's Marco's electrical site. Every job, crammed into one paragraph. |
| 3 | 6.6-10.0 | Existing: the search | Someone needs one job and hits a wall of text. Phone types "ev charger install", taps Ortiz Electric, lands on a wall of text, taps Back to results. Customer: "Do they even do EV chargers?" | Someone needs an EV charger. They hit a wall of text, and they're gone. |
| 4 | 10.0-13.4 | Proposed: site plan | The fix: give each main service its own page. Site plan draws: Home, Services, then Panel Upgrades, EV Chargers, Lighting, Generators. Dimension line: 1 page for each main service. | So redraw it. Give each main service its own page. |
| 5 | 13.4-16.8 | Detail A: EV charger page | Say what it is, where you work, and show the job. /ev-chargers page: EV Charger Installation, Level 2 charger for your garage, Serving Gainesville & nearby, two job photos. Callouts: 1 What the job is, 2 The area you serve, 3 Photos of this job. | Say what the job is, the area you cover, and show real photos of that work. |
| 6 | 16.8-20.4 | Detail A: continued | Add a typical timeline and one button to get a quote. 4 Typical timeline: Visit, Quote, Permit, Install. 5 One clear button: Get a quote (tapped). Same button on every service page. Marco's phone: New request, EV charger install. Title block stamped APPROVED. | Add a typical timeline, then one clear button to get a quote. |
| 7 | 20.4-24.0 | Issued for build | Logo. Want a page for every service you offer? Card: Every service page gets: What it is, Your area, Job photos, Timeline, Quote button. Send me a DM. thirdhandai.com | Want a page for every service you offer? Send me a DM. |

## Voiceover recording script (about 23 seconds)

Read it calm and confident, like an architect walking a client through the plans. Pauses are marked with a slash.

> Your Services page / might be hiding half your business.
>
> Here's Marco's electrical site. / Every job, / crammed into one paragraph.
>
> Someone needs an EV charger. / They hit a wall of text, / and they're gone.
>
> So redraw it. / Give each main service / its own page.
>
> Say what the job is, / the area you cover, / and show real photos of that work.
>
> Add a typical timeline, / then one clear button / to get a quote.
>
> Want a page for every service you offer? / Send me a DM.

## Post caption

If every job you do lives in one paragraph on one Services page, you're making customers dig. 📐

Someone looking for an EV charger install (or a panel upgrade, or a generator) wants a page that's clearly about that job. A wall of text doesn't answer "do they even do this?" fast enough, so they back out and call someone else.

Redraw it so each main service gets its own page:
• What the job is, in plain words
• The area you serve
• Real photos of that kind of job
• A typical timeline, so they know what to expect
• One clear button to get a quote

It also gives you a specific page to link when someone asks about that service.

Want a page for every service you offer? Send me a DM. More at thirdhandai.com.

#thirdhandai #smallbusiness #websitetips #contractorlife #gainesvillefl

## Alt text (stills)

1. Blueprint cover reading "Is your Services page hiding half your work?" with a wireframe Services page circled in a red revision cloud and an electrician in an orange work jacket saying "We do all of it!"
2. Wireframe Services page with one paragraph listing eleven electrical jobs, circled in red. Notes: 11 jobs, 1 paragraph; no job photos, no service area, no quote button.
3. Phone showing a Services page that's a wall of gray text and a "Back to results" button; a customer holding a phone wonders "Do they even do EV chargers?"
4. Blueprint site plan: Home, then Services, branching to four pages: Panel Upgrades, EV Chargers, Lighting, Generators. Dimension line: 1 page for each main service.
5. Wireframe EV charger page with numbered callouts: what the job is, the area you serve, photos of this job.
6. Rest of the EV charger page: a four-step typical timeline (visit, quote, permit, install) and a yellow "Get a quote" button being tapped; the electrician's phone shows a new EV charger install request; title block stamped Approved.
7. Third Hand AI logo, "Want a page for every service you offer?", a checklist card (what it is, your area, job photos, timeline, quote button) and a Send me a DM button.

## Files

- thirdhandai-reel-one-page-per-service.mp4 (with music)
- thirdhandai-reel-one-page-per-service-silent.mp4
- frame-01.png to frame-07.png
- thirdhandai-reel-one-page-per-service-contact-sheet.jpg
- src/ (build.py, people.py, music.py, fonts.py, logo)

Rebuild: fonts via `src/fonts.py` (npm @fontsource montserrat, architects-daughter, ibm-plex-mono), `python3 music.py 24.0 music.wav`, `FRAMEDIR=... python3 build.py`, then ffmpeg 30 fps crf 19 + aac 192k. Stills are frames 87, 189, 291, 393, 495, 603, 708. `python3 build.py check` asserts all text fits.

If approved, content-log Design line: architect's blueprints, navy title plate with sheet counter, compass tile and scrolling scale ruler on top; blue grid paper with white wireframes, revision clouds, a site-plan diagram, numbered callouts, north arrow and a corner title block stamped APPROVED; green drafting mat bottom with a pencil drawing a dimension line, sliding set square and compass drawing a circle; deep blueprint blue CTA with a white checklist card and yellow DM button.
