# put /tmp/rl/pieces.json on the branch lab-piecelist<suffix>
set -e; rm -rf /tmp/rl/askrepo; mkdir /tmp/rl/askrepo; cd /tmp/rl/askrepo; git init -q; git checkout -q -b lab-piecelist$1; cp /tmp/rl/pieces.json .; git add .; git -c user.name=Claude -c user.email=noreply@anthropic.com commit -qm "Pieces to be heard"
git push -q -f https://github.com/Mirdat/Maqraati lab-piecelist$1 && echo sent $1
