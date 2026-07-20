# Git Move Investigation

This investigation demonstrates how Git handles file history across moves.

The important detail is that Git does not store rename history as permanent metadata. When you later ask for history with `git log --follow`, Git tries to infer renames from content similarity.

The included script covers three cases:

1. Create a file, commit it, move it in its own commit, then edit it in a later commit. This is the reliable case: `git log --follow` shows the full history.
2. Create a file, then move it and rewrite it heavily in the same commit. This is the failure case: similarity drops enough that `git log --follow` stops at the move+rewrite commit.
3. Create a file, then move it and make only a small edit in the same commit. This usually still works, because Git can still infer the rename.

Run the demo with:

```bash
./gitmove/run-demo.sh
```

Conclusion:

- "Move in one commit, edit in another commit" is the safest pattern when you want history to be easy for Git to follow.
- "Move and edit in the same commit" is not automatically broken, but it becomes heuristic.
- If the edit is large enough, Git may stop connecting the new path to the old path.
