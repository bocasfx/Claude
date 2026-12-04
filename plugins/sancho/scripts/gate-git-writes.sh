#!/usr/bin/env bash
# PreToolUse(Bash) hook: ask before git/gh write operations, only when run by the sancho subagent.
input=$(cat)
agent_type=$(jq -r '.agent_type // empty' <<<"$input")
case "$agent_type" in
  sancho|rp:sancho) ;;          # replace "rp" with your plugin name if different
  *) exit 0 ;;                  # main session and other agents: no output, normal flow
esac
cmd=$(jq -r '.tool_input.command // empty' <<<"$input")
[ -z "$cmd" ] && exit 0

ask() {
  jq -n --arg r "$1" '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"ask",permissionDecisionReason:$r}}'
  exit 0
}

# Fail closed: git/gh mentioned alongside shell indirection we cannot parse.
if grep -Eq '(^|[^[:alnum:]_-])(git|gh)([^[:alnum:]_-]|$)' <<<"$cmd" &&
   grep -Eq '(^|[[:space:];&|(])(eval|sh|bash|zsh|xargs|source)([[:space:]]|$)|`|\$\(|<\(' <<<"$cmd"; then
  ask "sancho: git/gh inside shell indirection; cannot verify it is read-only. Approve?"
fi

# Split into simple commands on ; && || | & ( ) and newlines.
segments=$(printf '%s\n' "$cmd" | sed -e 's/&&/\n/g; s/||/\n/g' -e 's/[;|&()]/\n/g')

while IFS= read -r seg; do
  read -r -a w <<<"$(printf '%s' "$seg" | tr -d "\"'")"
  i=0
  while [ $i -lt ${#w[@]} ]; do
    case "${w[$i]}" in
      *=*|env|command|builtin|exec|nohup|time|nice) i=$((i+1)) ;;
      *) break ;;
    esac
  done
  [ $i -ge ${#w[@]} ] && continue
  prog=${w[$i]##*/}
  rest=("${w[@]:$((i+1))}")

  case "$prog" in
    git)
      j=0; n=${#rest[@]}; sub=""
      while [ $j -lt $n ]; do
        case "${rest[$j]}" in
          -C|-c|--git-dir|--work-tree|--namespace|--exec-path) j=$((j+2)) ;;
          -*) j=$((j+1)) ;;
          *) sub=${rest[$j]}; break ;;
        esac
      done
      args=("${rest[@]:$((j+1))}")
      case "$sub" in
        commit|add|push|rm|mv|reset|rebase|merge|cherry-pick|restore|clean|revert|pull|am)
          ask "sancho: git $sub (write). Approve?" ;;
        stash)
          case "${args[0]:-push}" in list|show) ;; *) ask "sancho: git stash ${args[0]:-push} (write). Approve?" ;; esac ;;
        tag)
          for a in "${args[@]}"; do case "$a" in -l|--list) ;; *) ask "sancho: git tag ... (create/delete). Approve?" ;; esac; done ;;
        branch)
          for a in "${args[@]}"; do
            case "$a" in
              -a|-r|-v|-vv|--list|-l|--show-current|--no-color|--color|--color=*|--sort=*|--format=*|--contains|--merged|--no-merged) ;;
              *) ask "sancho: git branch $a (create/delete/rename). Approve?" ;;
            esac
          done ;;
        checkout)
          for a in "${args[@]}"; do case "$a" in -b|-B|-t|--track|--orphan|--) ask "sancho: git checkout $a (new branch or file restore). Approve?" ;; esac; done ;;
        switch)
          for a in "${args[@]}"; do case "$a" in -c|-C|--create|--force-create|--orphan|-d|--detach) ask "sancho: git switch $a. Approve?" ;; esac; done ;;
      esac ;;
    gh)
      case "${rest[0]:-}" in
        pr)
          case "${rest[1]:-}" in
            ""|view|list|diff|checks|status) ;;
            *) ask "sancho: gh pr ${rest[1]} (write). Approve?" ;;
          esac ;;
        api)
          [ "${rest[1]:-}" = graphql ] && ask "sancho: gh api graphql (may mutate). Approve?"
          method=GET; body=0; k=1
          while [ $k -lt ${#rest[@]} ]; do
            a=${rest[$k]}
            case "$a" in
              -X|--method) k=$((k+1)); method=${rest[$k]:-GET} ;;
              -X*) method=${a#-X} ;;
              --method=*) method=${a#--method=} ;;
              -f|-F|--field|--raw-field|--input|-f*|-F*|--field=*|--raw-field=*|--input=*) body=1 ;;
            esac
            k=$((k+1))
          done
          method=$(printf '%s' "$method" | tr '[:lower:]' '[:upper:]')
          if [ "$body" = 1 ] || [ "$method" != GET ]; then ask "sancho: gh api $method (write). Approve?"; fi ;;
      esac ;;
  esac
done <<<"$segments"
exit 0
