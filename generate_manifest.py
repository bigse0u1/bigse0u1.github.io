#!/usr/bin/env python3
"""
generate_manifest.py
────────────────────
Run this script locally (or in GitHub Actions) to rebuild
_data/posts.json, _data/projects.json and _data/publications.json from your markdown files.

Usage:
  python generate_manifest.py

Place this file at the repo root and run it whenever you add new posts/projects.
Or set up a GitHub Action to run it automatically on push.
"""

import os, re, json
from datetime import datetime

def parse_frontmatter(text):
    """Extract YAML front matter as a dict (very simple parser)."""
    match = re.match(r'^---\s*\n(.*?)\n---\s*\n', text, re.DOTALL)
    if not match:
        return {}, text
    fm_text = match.group(1)
    content = text[match.end():]
    data = {}
    for line in fm_text.splitlines():
        m = re.match(r'^(\w[\w\-]*)\s*:\s*(.*)', line)
        if m:
            key, val = m.group(1), m.group(2).strip()
            # handle lists like [a, b, c]
            if val.startswith('[') and val.endswith(']'):
                val = [v.strip().strip('"\'') for v in val[1:-1].split(',') if v.strip()]
            else:
                val = val.strip('"\'')
            data[key] = val
    return data, content

def excerpt(content, length=160):
    """Generate a plain-text excerpt from markdown."""
    text = re.sub(r'!\[.*?\]\(.*?\)', '', content)  # remove images
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)  # links → text
    text = re.sub(r'[#*`>_~]', '', text)  # remove markdown symbols
    text = re.sub(r'\n+', ' ', text).strip()
    return text[:length] + ('…' if len(text) > length else '')

def search_text(content):
    """Whole body for the Study search. Keeps code and symbols (ROS2, snake_case, \\argmax)."""
    text = re.sub(r'!\[.*?\]\(.*?\)', ' ', content)       # remove images
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)  # links → text
    text = re.sub(r'<[^<>\n]+>', ' ', text)                  # html tags
    text = re.sub(r'\*\*|`', '', text)                        # bold / code marks
    return re.sub(r'\s+', ' ', text).strip()

def process_posts():
    posts = []
    posts_dir = '_posts'
    if not os.path.isdir(posts_dir):
        print(f"'{posts_dir}' directory not found, skipping posts.")
        return posts

    for fname in sorted(os.listdir(posts_dir), reverse=True):
        if not fname.endswith('.md'):
            continue
        path = os.path.join(posts_dir, fname)
        with open(path, encoding='utf-8') as f:
            text = f.read()

        fm, content = parse_frontmatter(text)
        if not fm.get('title'):
            continue

        # slug from filename: YYYY-MM-DD-title.md → title
        slug = re.sub(r'^\d{4}-\d{2}-\d{2}-', '', fname[:-3])

        # date from front matter or filename
        date = fm.get('date', '')
        if not date:
            m = re.match(r'^(\d{4}-\d{2}-\d{2})', fname)
            date = m.group(1) if m else ''

        cats = fm.get('categories', [])
        if isinstance(cats, str): cats = [cats]
        tags = fm.get('tags', [])
        if isinstance(tags, str): tags = [tags]

        posts.append({
            'slug': slug,
            'title': fm['title'],
            'date': date,
            'categories': cats,
            'tags': tags,
            'description': fm.get('description', ''),
            'excerpt': excerpt(content),
            'body': search_text(content),
            'path': path.replace(os.sep, '/')
        })

    return posts

def process_projects():
    projects = []
    proj_dir = '_projects'
    if not os.path.isdir(proj_dir):
        print(f"'{proj_dir}' directory not found, skipping projects.")
        return projects

    for fname in sorted(os.listdir(proj_dir), reverse=True):
        if not fname.endswith('.md'):
            continue
        path = os.path.join(proj_dir, fname)
        with open(path, encoding='utf-8') as f:
            text = f.read()

        fm, content = parse_frontmatter(text)
        if not fm.get('title'):
            continue

        slug = fname[:-3]
        tags = fm.get('tags', [])
        if isinstance(tags, str): tags = [tags]

        projects.append({
            'slug': slug,
            'title': fm['title'],
            'date': fm.get('date', ''),
            'description': fm.get('description', excerpt(content, 120)),
            'image': fm.get('image', ''),
            'status': fm.get('status', ''),
            'end': fm.get('end', ''),
            'role': fm.get('role', ''),
            'org': fm.get('org', ''),
            'category': fm.get('category', ''),
            'partner': fm.get('partner', ''),
            'partner_url': fm.get('partner_url', ''),
            'partner_logo': fm.get('partner_logo', ''),
            'partner_logo_height': fm.get('partner_logo_height', ''),
            'partner_logo_invert': str(fm.get('partner_logo_invert', '')).lower() in ('true', 'yes', '1'),
            'partner_color': fm.get('partner_color', ''),
            'github': fm.get('github', ''),
            'demo': fm.get('demo', ''),
            'tags': tags,
            'path': path.replace(os.sep, '/')
        })

    return projects

def process_publications():
    pubs = []
    pub_dir = '_publications'
    if not os.path.isdir(pub_dir):
        print(f"'{pub_dir}' directory not found, skipping publications.")
        return pubs

    for fname in sorted(os.listdir(pub_dir), reverse=True):
        if not fname.endswith('.md'):
            continue
        path = os.path.join(pub_dir, fname)
        with open(path, encoding='utf-8') as f:
            text = f.read()

        fm, _ = parse_frontmatter(text)
        if not fm.get('title'):
            continue

        # date shown as YYYY/MM (front matter may say 2026-11 or 2026-11-11)
        raw_date = str(fm.get('date', '')).replace('-', '/')
        date = raw_date[:7]

        # only the links that actually have an address become buttons
        links = {}
        for key, label in (('arxiv', 'arXiv'), ('paper', 'Paper'), ('project', 'Project'), ('code', 'Code')):
            if fm.get(key):
                links[label] = fm[key]

        pubs.append({
            'slug': fname[:-3],
            'title': fm['title'],
            'authors': fm.get('authors', ''),
            'venue': fm.get('venue', ''),
            'venueUrl': fm.get('venue_url', ''),
            'date': date,
            'sort': raw_date,   # full date (with day) only decides the order
            'type': fm.get('type', ''),
            'badge': fm.get('badge', ''),
            'image': fm.get('image', ''),
            'links': links,
        })

    return pubs

def main():
    os.makedirs('_data', exist_ok=True)

    posts = process_posts()
    projects = process_projects()
    publications = process_publications()

    with open('_data/posts.json', 'w', encoding='utf-8') as f:
        json.dump(posts, f, ensure_ascii=False, indent=2)
    print(f'✓ _data/posts.json — {len(posts)} posts')

    with open('_data/projects.json', 'w', encoding='utf-8') as f:
        json.dump(projects, f, ensure_ascii=False, indent=2)
    print(f'✓ _data/projects.json — {len(projects)} projects')

    with open('_data/publications.json', 'w', encoding='utf-8') as f:
        json.dump(publications, f, ensure_ascii=False, indent=2)
    print(f'✓ _data/publications.json — {len(publications)} publications')

if __name__ == '__main__':
    main()
