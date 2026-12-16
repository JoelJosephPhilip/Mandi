#!/bin/sh
# Run this before the first start. Nothing is written anywhere.
cd "$(dirname "$0")" || exit 1
[ -f .env ] || { echo "Create .env first: cp env.example .env, then fill it in."; exit 1; }

echo "== 1. Can this server reach the sources? (000 = blocked or unreachable)"
for u in https://api.data.gov.in https://krama.karnataka.gov.in https://agriculture.ap.gov.in \
         https://api.emandikaran-pb.in https://www.msamb.com https://www.upkrishivipran.in \
         https://www.commodityonline.com https://megamb.gov.in; do
  printf '%s ' "$(curl -s -m 20 -o /dev/null -w '%{http_code}' "$u")"; echo "$u"
done

echo
echo "== 2. Can it reach the database? (prints a few collection names)"
docker compose run --rm --no-deps --entrypoint python scraper -c "
import os
from pymongo import MongoClient
c = MongoClient(os.environ['MONGO_URI'], serverSelectionTimeoutMS=8000)
print(c[os.environ['MANDI_DB_NAME']].list_collection_names()[:6])"

echo
echo "== 3. Is the key set, and does it return full pages? (expect 100)"
docker compose run --rm --no-deps --entrypoint python scraper -c "
import os, requests
k = os.environ.get('DATA_GOV_IN_API_KEY', '')
print('key set:', bool(k))
r = requests.get('https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070',
    params={'api-key': k, 'format': 'json', 'limit': 100}, headers={'User-Agent': 'Mozilla/5.0'}, timeout=60)
print('HTTP', r.status_code, '| records returned:', len(r.json().get('records', [])))"
