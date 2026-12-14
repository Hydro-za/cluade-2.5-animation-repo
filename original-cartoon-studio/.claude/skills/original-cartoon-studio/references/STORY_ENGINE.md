# Story Engine — Original Cartoon Studio

## Primary editorial direction

Prioritize true stories: unusual real events, survival, strange experiments, engineering incidents, inventions, science, mysteries with documented facts, human achievements and surprising everyday explanations. Fiction and hypothetical stories may be produced when the user asks, but label them clearly.

The example observation that true stories may perform better is a hypothesis, not a guaranteed platform rule. Track channel results and learn from the user's own analytics rather than claiming a universal 4× effect.

## 1. Topic discovery

Find complete stories, not disconnected facts. A promising idea should have:
- A clear central person, place, object, event or question.
- A surprising premise that can be explained quickly.
- Escalation, conflict, stakes or a sequence of discoveries.
- A concrete climax or payoff.
- Strong visual opportunities for 3D animation.
- Enough reliable evidence to tell accurately.

Score candidate stories from 1–5 on:
- Hook strength.
- Curiosity gap.
- Emotional impact.
- Escalation potential.
- Visual/animation potential.
- Originality relative to common coverage.
- Evidence quality.
- Fit for 45–60 seconds.

Do not select a story solely because its headline sounds shocking.

## 2. Research and fact-checking

For true stories:
- Search for primary sources where possible: official reports, court records, original research, archival records, direct interviews or institutional histories.
- Cross-check important claims with independent credible sources.
- Record dates, names, locations, quantities and uncertainty.
- Distinguish documented facts from disputed accounts, legends, theories and speculation.
- Do not invent dialogue, thoughts, motives or scenes.
- Do not state a disputed explanation as fact.
- Keep a source list in `SOURCES.md`.
- If a claim cannot be verified, omit it or clearly qualify it.

Dramatization may simplify chronology for clarity but must not change material facts. Do not invent scenes and present them as authentic footage.

## 3. Hook workshop — highest priority

The first 1–2 seconds are among the most important parts of the Short.

Generate at least 5 distinct hook candidates before choosing one. Evaluate each for:
- Immediate comprehension.
- Surprise or tension.
- Specificity.
- Truthfulness.
- Curiosity gap.
- Visual potential.
- Whether the story pays it off.

Preferred hook approaches:
- A startling documented outcome.
- A strange contradiction.
- A high-stakes question.
- An unusual choice or consequence.
- A vivid, specific detail that makes viewers ask "how?"

Avoid:
- Greetings.
- "Hey guys."
- Slow context-first introductions.
- Generic "Did you know?" openings.
- Vague claims such as "something crazy happened."
- Misleading clickbait.
- A hook that promises something the story does not deliver.

The chosen hook must be truthful, specific, easy to understand when heard once, and immediately visualizable. Start with the most compelling part, then provide context.

## 4. Story structure for 45–60 seconds

**Hard limit (owner rule):** the narration script must be UNDER 145 words. Count only the spoken words; cut, never pad.
**Owner rule:** every voiceover is sped up 1.3x (pitch kept) before timing: `python3 studio.py narration VO.mp3 productions/<p>/audio/narration.wav`. All shot timing uses the sped-up file.

Use a flexible structure:
1. Hook (first 1–2 seconds).
2. Essential setup.
3. Escalation or discovery.
4. Twist, climax or most surprising fact.
5. Payoff and concise final line.

Do not force every story into an identical formula. The structure should serve the event. Remove details that do not advance understanding, suspense, emotion or payoff.

## 5. Script writing

- Write natural spoken language, not essay prose.
- Use clear sentences and concrete verbs.
- Avoid unnecessary dates and names unless they matter.
- Explain technical details simply without making them inaccurate.
- Vary sentence length for rhythm.
- Make each sentence create an image or action opportunity.
- Estimate duration, but let the actual ElevenLabs MP3 determine final shot timing.
- Never pad a story to hit a duration. If the story needs more or less time, tell the user.

## 6. Script package

Present two separate deliverables.

### A. ElevenLabs narration script
- Only the words to be spoken.
- No camera directions, scene labels, sound effects or bracketed production notes.
- Clean punctuation and paragraph breaks for natural narration.
- Copy-ready and clearly separated from all other content.
- Include a suggested voice delivery note separately, not inside the narration text.

### B. Animation brief
For each beat include:
- Narration phrase.
- Story purpose.
- Suggested action or reveal.
- Character(s), location and props.
- Emotional expression.
- Visual transition opportunity.

The user copies the narration script into ElevenLabs, generates the voiceover and uploads the MP3. Do not start final audio-timed production until the voice file is available, unless the user explicitly requests a silent animatic first.

## 7. Retention and pacing

- Give viewers a reason to continue at every beat.
- Escalate information, stakes or visual novelty.
- Avoid repeating the same fact in different words.
- Use visual reveals and reactions to reinforce important information.
- Do not make every sentence a cliffhanger; preserve credibility and natural flow.
- Pay off the opening promise.
- End cleanly; avoid a forced "like and subscribe" unless requested.

## 8. Learning loop

When the user provides analytics or performance results, record:
- Topic category.
- Hook type.
- Duration.
- Retention curve and drop-off points if available.
- Average view duration.
- Rewatch/engagement indicators if available.
- What was learned.

Use actual channel evidence to refine topic selection and hook patterns. Never claim guaranteed virality.
