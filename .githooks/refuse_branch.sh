#!/bin/sh
# Push guard, called by .githooks/pre-push with the hook's own stdin: only the
# squashed branch `main` may be pushed.
# The branch `old` holds the full development history, whose early commits
# contain web/data.json (data extracted from the Psycom guides), so it must
# never reach a remote. Any other branch is refused too, to be safe: push it
# with --no-verify if that is really intended.
#
# git feeds one line per pushed ref on stdin:
#   <local ref> <local sha> <remote ref> <remote sha>
status=0
while read -r local_ref local_sha remote_ref remote_sha; do
    # Deleting a remote branch sends "(delete)" as local ref: allowed.
    [ "$local_ref" = "(delete)" ] && continue
    case "$local_ref" in
        refs/heads/old)
            echo "pre-push: refusing to push 'old' (full history with the data)." >&2
            status=1 ;;
        refs/heads/main) ;;
        *)
            echo "pre-push: refusing to push '$local_ref', only 'main' may be pushed." >&2
            status=1 ;;
    esac
    case "$remote_ref" in
        refs/heads/main) ;;
        *)
            echo "pre-push: refusing to push to remote ref '$remote_ref', only 'main'." >&2
            status=1 ;;
    esac
done
exit $status
