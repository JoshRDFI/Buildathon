from __future__ import annotations
import os, tempfile, subprocess
from pydriller import Repository
from embeddings import embed_chunks
from db import connect, init_db, upsert_commit, upsert_commit_files, upsert_vector

def clone_if_needed(repo_url: str, dest: str):
    if os.path.exists(os.path.join(dest, '.git')): return
    subprocess.check_call(['git', 'clone', '--no-tags', '--progress', repo_url, dest])

def iter_commits(repo_path: str):
    yield from Repository(path_to_repo=repo_path, only_no_merge=False).traverse_commits()

def index_repo(repo_url: str, repo_id: str | None = None):
    repo_id = repo_id or os.path.basename(repo_url).removesuffix('.git')
    with tempfile.TemporaryDirectory() as tmp:
        repo_path = os.path.join(tmp, repo_id)
        clone_if_needed(repo_url, repo_path)
        conn = connect(); init_db(conn)
        to_texts, to_meta = [], []
        for c in iter_commits(repo_path):
            doc = {
                'id': c.hash, 'repo_id': repo_id,
                'author_name': c.author.name, 'author_email': c.author.email,
                'authored_date': c.author_date.isoformat(), 'committed_date': c.committer_date.isoformat(),
                'message': c.msg, 'insertions': c.insertions, 'deletions': c.deletions,
            }
            upsert_commit(conn, doc)
            files = [{
                'path': m.new_path or m.old_path, 'change_type': m.change_type.name,
                'lines_added': m.added, 'lines_deleted': m.deleted,
            } for m in c.modified_files]
            upsert_commit_files(conn, c.hash, files)
            top_paths = [f['path'] for f in files[:5] if f['path']]
            text = f"{c.msg}\nFiles: " + ', '.join(top_paths)
            to_texts.append(text)
            to_meta.append({'id': c.hash, 'repo_id': repo_id, 'kind': 'commit', 'text': text})
        conn.commit()
        B = 256
        for i in range(0, len(to_texts), B):
            vecs = embed_chunks(to_texts[i:i+B])
            for meta, emb in zip(to_meta[i:i+B], vecs):
                upsert_vector(conn, meta, emb)
        conn.commit()

if __name__ == '__main__':
    import sys
    if len(sys.argv) < 2:
        print('Usage: python -m ctm.index_repo <repo_url> [repo_id]'); raise SystemExit(2)
    index_repo(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
