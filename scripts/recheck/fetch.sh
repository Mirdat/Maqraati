# fetch all finished parts of what was heard into /tmp/rl/lab2 (each only once)
cd /home/claude/maqraati; mkdir -p /tmp/rl/lab2; touch /tmp/rl/got
git ls-remote origin 'refs/heads/lab-*' | while read h r; do b=${r#refs/heads/}; case "$b" in lab-*_[0-9]*) ;; *) continue;; esac; grep -q "^$h $b$" /tmp/rl/got && continue
 git fetch -q --depth 1 origin +$r:refs/lab/$b && git archive refs/lab/$b | tar x -C /tmp/rl/lab2 && echo "$h $b" >> /tmp/rl/got && echo got $b; done
for d in /tmp/rl/lab2/*; do echo -n "$(basename $d):$(ls $d | wc -l) "; done; echo
