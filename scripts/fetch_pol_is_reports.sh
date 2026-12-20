#!/bin/bash
# pol.is の公開レポートのエクスポートを 1 件ずつ取る。curl の既定の UA、間隔 1.5 秒
# usage: fetch_pol_is_reports.sh <ids.txt> <outdir> [host]
ids=$1; out=$2; host=${3:-pol.is}
for r in $(cat "$ids"); do
  d="$out/$r"; mkdir -p "$d"
  for f in summary.csv comments.csv votes.csv participant-votes.csv; do
    [ -s "$d/$f" ] && continue
    code=$(curl -s --max-time 600 -o "$d/$f.part" -w "%{http_code}" "https://$host/api/v3/reportExport/$r/$f")
    if [ "$code" = "200" ]; then mv "$d/$f.part" "$d/$f"; else mv "$d/$f.part" "$d/$f.err.$code" 2>/dev/null; echo "$r $f $code" >> "$out/../fetch-errors.log"; fi
    echo "$(date +%H:%M:%S) $r $f $code"
    sleep 1.5
    [ "$f" = "summary.csv" ] && [ "$code" != "200" ] && break
  done
done
echo done
