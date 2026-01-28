# Git Repository Setup Guide

This guide will help you initialize a Git repository and push the code to GitHub.

## Prerequisites

- Git installed on your system
- GitHub account
- GitHub CLI (optional) or web interface access

## Step 1: Initialize Local Git Repository

```bash
cd document_intelligence

# Initialize git
git init

# Add all files
git add .

# Create initial commit
git commit -m "Initial commit: Document Intelligence Backend

- Multi-agent architecture (Ingestion, Indexing, QA agents)
- FastAPI REST API with 6 endpoints
- FAISS vector database integration
- PDF parsing and image OCR support
- Comprehensive documentation and examples"
```

## Step 2: Create GitHub Repository

### Option A: Using GitHub Web Interface

1. Go to https://github.com/new
2. Repository name: `document-intelligence`
3. Description: "AI-powered document intelligence backend with multi-agent workflow"
4. Choose public or private
5. Don't initialize with README (we have one)
6. Click "Create repository"

### Option B: Using GitHub CLI

```bash
gh repo create document-intelligence \
  --description "AI-powered document intelligence backend with multi-agent workflow" \
  --public \
  --source=. \
  --remote=origin \
  --push
```

## Step 3: Add Remote and Push

```bash
# Add remote (replace YOUR_USERNAME with your GitHub username)
git remote add origin https://github.com/YOUR_USERNAME/document-intelligence.git

# Rename branch to main (if on master)
git branch -M main

# Push to GitHub
git push -u origin main
```

## Step 4: Verify on GitHub

1. Visit https://github.com/YOUR_USERNAME/document-intelligence
2. Verify all files are there
3. Check that README.md displays properly

## Step 5: (Optional) Add Shields & Badges

Edit README.md to add badges:

```markdown
# Document Intelligence Backend

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104-green.svg)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

...rest of README...
```

Then commit:

```bash
git add README.md
git commit -m "Add badges to README"
git push
```

## Step 6: (Optional) Add License

Create LICENSE file (MIT License):

```bash
# Download MIT license
curl https://opensource.org/licenses/MIT -o LICENSE
```

Or copy from: https://opensource.org/licenses/MIT

Then commit:

```bash
git add LICENSE
git commit -m "Add MIT license"
git push
```

## Step 7: (Optional) Enable GitHub Pages

For hosting documentation:

1. Go to Settings → Pages
2. Source: Deploy from a branch
3. Branch: main
4. Folder: / (root)
5. Save

Then create `docs/` folder:

```bash
mkdir -p docs
cp README.md docs/index.md
cp ARCHITECTURE.md docs/
cp TRADEOFFS.md docs/
git add docs/
git commit -m "Add documentation for GitHub Pages"
git push
```

## Step 8: (Optional) Create Release

```bash
# Tag the release
git tag -a v1.0.0 -m "Release 1.0.0: Initial production release"

# Push tags
git push origin v1.0.0
```

On GitHub:

1. Go to Releases
2. Click "Create a release"
3. Tag: v1.0.0
4. Title: "Document Intelligence Backend v1.0.0"
5. Description:

````markdown
## Features

- Multi-agent architecture with 3 agents
- FastAPI REST API
- FAISS vector database
- PDF parsing and image OCR
- Comprehensive documentation

## Installation

```bash
pip install -r requirements.txt
python main.py
```
````

## Documentation

- [README](README.md)
- [Architecture](ARCHITECTURE.md)
- [Design Decisions](TRADEOFFS.md)
- [Quick Start](QUICKSTART.md)

````

## Workflow: Future Updates

### Feature Branch Workflow
```bash
# Create feature branch
git checkout -b feature/new-feature

# Make changes
# ...

# Commit
git add .
git commit -m "Add new feature"

# Push
git push origin feature/new-feature

# On GitHub, create Pull Request
# Review, merge to main
````

### Commit Message Convention

```
# Format: <type>: <subject>

# Types:
# - feat: A new feature
# - fix: A bug fix
# - docs: Documentation changes
# - refactor: Code refactoring
# - test: Adding tests
# - chore: Build, CI, dependencies

# Examples:
git commit -m "feat: add LLM-based answer generation"
git commit -m "fix: handle corrupt PDF files gracefully"
git commit -m "docs: update deployment guide"
```

## Repository Structure on GitHub

```
document-intelligence/
├── README.md                    ← Main documentation
├── LICENSE                      ← MIT License
├── app/                         ← Source code
├── requirements.txt             ← Dependencies
├── main.py                      ← Entry point
├── QUICKSTART.md                ← Setup guide
├── ARCHITECTURE.md              ← Design documentation
├── TRADEOFFS.md                 ← Design decisions
├── PROJECT_SUMMARY.md           ← Project overview
├── test_api.py                  ← Tests
├── Postman_Collection.json      ← API tests
├── curl_examples.sh             ← Examples
└── .gitignore                   ← Git ignore rules
```

## GitHub Issue Templates

Create `.github/ISSUE_TEMPLATE/bug_report.md`:

```markdown
---
name: Bug Report
about: Report a bug
title: "[BUG] "
labels: bug
---

## Describe the Bug

A clear description of what the bug is.

## Steps to Reproduce

1. ...
2. ...

## Expected Behavior

What should happen?

## Actual Behavior

What actually happens?

## Environment

- Python version:
- OS:
- OS version:

## Additional Context

Any other context?
```

Create `.github/ISSUE_TEMPLATE/feature_request.md`:

```markdown
---
name: Feature Request
about: Suggest a feature
title: "[FEATURE] "
labels: enhancement
---

## Description

Description of the feature.

## Motivation

Why is this needed?

## Proposed Solution

How should it work?

## Alternatives

Other approaches considered?
```

## Recommended Initial PR

When submitting for review, include:

````markdown
## Summary

Multi-agent document intelligence backend with:

- 3 specialized agents (Ingestion, Indexing, QA)
- FastAPI REST API
- FAISS vector database
- PDF + image support
- Comprehensive documentation

## Architecture

- Ingestion Agent: Text extraction from PDFs/images
- Indexing Agent: Chunking, embeddings, vector storage
- QA Agent: Semantic search and answer generation
- Service Layer: Orchestrates agent workflows
- API Layer: RESTful interface

## Documentation

- README.md: Feature overview and setup
- ARCHITECTURE.md: System design details
- TRADEOFFS.md: Design decisions and roadmap
- QUICKSTART.md: Fast setup guide
- CODE: Well-commented, type-hinted

## Testing

- Integration tests in test_api.py
- Postman collection for manual testing
- Curl examples for CLI testing

## Setup

```bash
pip install -r requirements.txt
python main.py
```
````

Visit http://localhost:8000/api/docs for API documentation.

## Notes

- Synchronous processing (good for MVP)
- Local FAISS index (can scale to millions)
- No external API dependencies
- Ready for production deployment

See TRADEOFFS.md for future improvements and upgrade path.

````

## GitHub Actions (Optional CI/CD)

Create `.github/workflows/tests.yml`:

```yaml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ['3.9', '3.10', '3.11']

    steps:
    - uses: actions/checkout@v3
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: ${{ matrix.python-version }}

    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install pytest

    - name: Lint with flake8
      run: |
        flake8 app/ main.py --count --max-line-length=127
      continue-on-error: true

    - name: Run tests
      run: pytest test_api.py -v
````

## Summary

You now have:
✅ Local git repository initialized
✅ All files committed
✅ Ready to push to GitHub
✅ Clear contribution guidelines
✅ Optional CI/CD setup

## Next Steps

1. Push to GitHub: `git push -u origin main`
2. Verify repository on GitHub
3. Share the URL: `https://github.com/YOUR_USERNAME/document-intelligence`
4. Document in your submission

---

**Happy sharing! 🎉**
