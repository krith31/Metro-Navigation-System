# Metro Route Lab

A buildless website for exploring the C++ project's sample metro network.
Searchable, keyboard-accessible dropdowns offer all 40 stations. Compare
Dijkstra, BFS and DFS; inspect each leg's distance and estimated time; and
distinguish interchange stations from actual line changes.

## Local preview

Requires Node.js 20 or newer. No packages need to be installed.

```text
node tools/preview.mjs
```

Open the printed local URL. Browser modules require serving over HTTP rather
than opening the HTML file directly.

## Verification

```text
node --test tests/routing.test.mjs
```

The browser-side algorithms preserve the C++ engine's neighbor order and routing
objectives. Tests compare all station pairs to independent minimum-distance
and minimum-hop references and check paths, transfers and input suggestions.

The dataset in `dist/network-data.js` is generated from the parent project's
`src/MetroData.cpp`. To synchronize after changing the C++ sample network:

```text
python tools/sync-network.py
```

This is a teaching model. The connections are simplified, distances and times
are estimates, and fares use demonstration slabs. No live services or APIs are
used. `.openai/hosting.json` retains the Sites project identity and static output.
