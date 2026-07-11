# AI Builders Academy

This repository contains curriculum materials for teaching kids how to build with AI using a practical "vibe coding" approach.

## What is in this repo?

- `slides/vibe-coding-curriculum.html` - a browser-based slide deck for teaching the course.
- `slides/weekly/` - four separate weekly lesson-plan slide files, one presentation per lesson.
- `docs/original/ai_builders_academy_4lesson_plan.html` - the four-lesson curriculum plan.
- `guides/git-for-teachers.md` - a simple Git workflow for updating and sharing files.

## How to use the slides

If tutors need a separate link for each lesson, use the files in:

```text
slides/weekly/
```

There is also a browser-based version you can open locally:

```text
slides/vibe-coding-curriculum.html
```

Use the arrow keys, spacebar, or on-screen buttons to move through the slides.

## Course idea

Students learn that AI is not magic and not just a chatbot. It is a creative building partner. They practice asking clearly, testing results, improving projects, and explaining what they changed.

The course is built around four 90-minute lessons:

1. AI teammate foundations: ChatGPT, prompt basics, and a personal assistant
2. Codex build studio: VS Code setup, web UI, and a Space Invaders starter
3. AI agents and research workflows: MCP, YouTube research, browser use, and safety
4. Final agent project: OpenClaw/OAuth concepts, demo practice, and presentations

## Updating the repo

You do not need to upload files one at a time. Work on a useful batch of changes, then commit and push the batch.

Typical flow:

```bash
git status
git add .
git commit -m "Update curriculum slides"
git push
```

People can then download or pull the newest version from GitHub.

## Star Squadron game

Run the included Galaga-style shooter with:

```bash
python3 -m pip install -r requirements-game.txt
python3 galaga.py
```

Move with A/D or the arrow keys, fire with Space, pause with P, and quit with Escape.
