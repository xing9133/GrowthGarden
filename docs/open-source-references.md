# Open-source reference projects / 开源参考项目

Reviewed 2026-12-03. The current GrowthGarden implementation is original JavaScript; no third-party source code or assets from these projects have been copied into the app in V2.3. Educational activities are not validated diagnostic tests.

| Resource | URL | Design reference / next action | License considerations |
|---|---|---|---|
| GCompris | https://github.com/KDE/gcompris ; https://gcompris.net/screenshots-zh_CN.html | Search, visual and auditory memory, untimed activity levels; review touch UI and feedback. | GPL-family code; inspect actual file and asset license before reuse. |
| Little Explorer | https://github.com/pazarman/little-explorer | Voice-first toddler interaction, independent mini-game modules and PWA. | Verify actual LICENSE before copying code; design reference only. |
| Cboard | https://github.com/cboard-org/cboard | Optional spoken request cards, accessibility, offline interface. | GPLv3 code; separate licenses for symbols. |
| GIRAF | https://github.com/aau-giraf ; https://giraf.cs.aau.dk/apps/weekplanner/ | Flexible visual daily schedule, activity completion and transitions. | Check individual repository license. |
| jsPsych | https://github.com/jspsych/jsPsych ; https://github.com/jspsych/jspsych-contrib | State transitions for search and rule-based tasks; no normative scoring or reaction-time assessment in GrowthGarden. | Inspect library and plugin licenses separately. |
| Mulberry Symbols | https://github.com/mulberrysymbols/mulberry-symbols | Candidate vector pictograms; select child-appropriate concepts and visually verify before adding. | CC BY-SA 4.0; attribution: Mulberry Symbols by Steve Lee. |
| ARASAAC | https://arasaac.org/terms-of-use | Candidate actions, abstract concepts and communication cards. | CC BY-NC-SA; non-commercial restriction, credit Government of Aragón and Sergio Palao, preserve applicable license. |
| StoryWeaver | https://storyweaver.org.in/ | Candidate sequential picture books and retelling activities. | Verify per-book license and author, illustrator, translator and other required credits; distinguish video/read-along licenses. |

## Implemented from design concepts in V2.3
- Six-option visual search (12 variants), explicit two-rule switches (8), untimed stop/go signal matching (8), spoken-clue listening (8; not actual environmental audio).
- Eight optional spoken request cards available on home and during training/pauses; basic needs never depend on task completion.
- Three configurable visual routine slots, each may be completed, skipped or reset independently.
- Sixteen additional social situations, structured caregiver observations separate from scored practice.
- All data stays local, no external symbol service calls.

## Next
1. Curate same-origin licensed assets with attribution, visual checks and age/culture suitability; do not use unverified or misleading depictions. Prefer real photographs for vehicles and objects, pictograms for routine/abstract actions.
2. Improve authentic story illustrations and natural sound library under separate licenses.
3. PWA offline cache and mobile interaction validation; no external audio/network without clear parent control.
4. Optional AI supports adult planning, not autonomous child evaluation; no private data sent by default.

## V2.5 asset import
Five original Mulberry examples are now stored locally under `assets/symbols/` with individual source URLs and source blob SHAs in `credits.json`. License: CC BY-SA 4.0, Mulberry Symbols by Steve Lee. They are caregiver teaching previews, not photographs or automatically scored stimuli. No upstream application code was copied. The PWA caches these public static assets.
