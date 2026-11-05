import test from 'node:test';
import assert from 'node:assert/strict';
import { ALGORITHMS, network, buildNetwork, planRoute, compareRoutes, calculateFare, resolveStation, suggestStations } from '../dist/routing.js';

const segment = (from, to, distance, time = 1) => ({ from, to, distance, time });
const small = () => buildNetwork([{ line: 'Yellow', segments: [segment('A', 'B', 2, 3), segment('B', 'C', 3, 4), segment('C', 'D', 1.5, 2), segment('D', 'E', 4, 6), segment('A', 'E', 15, 20)] }]);

function validatePath(graph, result, source, destination) {
  assert.equal(result.found, true);
  assert.equal(result.path[0], source);
  assert.equal(result.path.at(-1), destination);
  assert.equal(result.totalStops, result.path.length - 1);
  assert.equal(new Set(result.path).size, result.path.length);
  let km = 0, time = 0;
  result.path.slice(1).forEach((name, index) => {
    const edge = graph.adjacency.get(result.path[index]).find(item => item.destination === name);
    assert.ok(edge, 'Every consecutive pair must have an edge.');
    km += edge.distance;
    time += edge.time;
  });
  assert.ok(Math.abs(result.totalDistance - km) < 1e-8);
  assert.equal(result.totalTime, time);
  assert.equal(result.fare, calculateFare(km));
  assert.equal(result.segments.length, result.totalStops);
  for (const leg of result.segments) {
    if (leg.line) {
      assert.ok(graph.stations.get(leg.from).lines.includes(leg.line));
      assert.ok(graph.stations.get(leg.to).lines.includes(leg.line));
    }
  }
  const transfers = [];
  for (let i = 1; i < result.segments.length; i++) {
    const before = result.segments[i - 1].line;
    const after = result.segments[i].line;
    if (before && after && before !== after) transfers.push(result.path[i]);
  }
  assert.deepEqual(result.interchanges, transfers);
}

test('The sample dataset has 40 unique stations, 41 symmetric edges and 5 interchanges', () => {
  assert.equal(network.stations.size, 40);
  assert.equal(network.edgeCount, 41);
  assert.deepEqual(network.lineNames, ['Yellow', 'Blue', 'Red', 'Green', 'Violet']);
  assert.equal([...network.adjacency.values()].flat().length, 82);
  assert.deepEqual([...network.stations.values()].filter(station => station.isInterchange).map(station => station.name).sort(), ['Central Secretariat', 'Inderlok', 'Kashmere Gate', 'Mandi House', 'Rajiv Chowk']);
  for (const [from, edges] of network.adjacency) for (const edge of edges) {
    assert.deepEqual(network.adjacency.get(edge.destination).find(item => item.destination === from), { destination: from, distance: edge.distance, time: edge.time });
  }
});

test('Dijkstra and BFS choose different objective-optimal routes', () => {
  const graph = small();
  const dijkstra = planRoute('A', 'E', 'dijkstra', graph);
  const bfs = planRoute('A', 'E', 'bfs', graph);
  assert.deepEqual(dijkstra.path, ['A', 'B', 'C', 'D', 'E']);
  assert.equal(dijkstra.totalDistance, 10.5);
  assert.equal(dijkstra.totalTime, 15);
  assert.equal(dijkstra.totalStops, 4);
  assert.equal(dijkstra.fare, 30);
  assert.deepEqual(bfs.path, ['A', 'E']);
  assert.equal(bfs.totalDistance, 15);
  assert.equal(bfs.totalTime, 20);
  assert.equal(bfs.totalStops, 1);
});

test('The default journey shows the difference on the actual metro sample', () => {
  const [dijkstra, bfs, dfs] = compareRoutes('Kashmere Gate', 'Mandi House');
  assert.ok(Math.abs(dijkstra.totalDistance - 5.9) < 1e-8);
  assert.equal(dijkstra.totalStops, 5);
  assert.equal(dijkstra.totalTime, 12);
  assert.deepEqual(dijkstra.interchanges, []);
  assert.ok(Math.abs(bfs.totalDistance - 6.3) < 1e-8);
  assert.equal(bfs.totalStops, 4);
  assert.deepEqual(bfs.interchanges, ['Rajiv Chowk']);
  assert.equal(dfs.found, true);
});

test('Passing an interchange on Yellow requires no line change', () => {
  const result = planRoute('New Delhi', 'Patel Chowk');
  assert.deepEqual(result.path, ['New Delhi', 'Rajiv Chowk', 'Patel Chowk']);
  assert.equal(result.totalTime, 4);
  assert.equal(result.fare, 20);
  assert.deepEqual(result.interchanges, []);
  assert.deepEqual(result.segments.map(leg => leg.line), ['Yellow', 'Yellow']);
  assert.equal(network.stations.get('Rajiv Chowk').isInterchange, true);
});

test('A real change within the sample is shown in both travel directions', () => {
  for (const [from, to] of [['New Delhi', 'Barakhamba Road'], ['Barakhamba Road', 'New Delhi']]) {
    const result = planRoute(from, to);
    assert.deepEqual(result.interchanges, ['Rajiv Chowk']);
    validatePath(network, result, from, to);
  }
});

test('The shared-line inference avoids unnecessary changes', () => {
  const graph = buildNetwork([
    { line: 'Yellow', segments: [segment('A', 'B', 1), segment('B', 'C', 1)] },
    { line: 'Blue', segments: [segment('A', 'B', 1), segment('B', 'C', 1), segment('C', 'D', 1)] },
  ]);
  const result = planRoute('A', 'D', 'dijkstra', graph);
  assert.deepEqual(result.interchanges, []);
  assert.deepEqual(result.segments.map(leg => leg.line), ['Blue', 'Blue', 'Blue']);
});

test('All modes handle same-station, unknown and disconnected requests', () => {
  const graph = buildNetwork([{ line: 'Yellow', segments: [segment('A', 'B', 1), segment('C', 'D', 1)] }]);
  for (const algorithm of Object.keys(ALGORITHMS)) {
    const same = planRoute('A', 'A', algorithm, graph);
    assert.deepEqual(same.path, ['A']);
    assert.equal(same.totalDistance, 0);
    assert.equal(same.totalTime, 0);
    assert.equal(same.fare, 0);
    assert.equal(same.totalStops, 0);
    assert.deepEqual(same.interchanges, []);
    for (const endpoints of [['A', 'C'], ['Missing', 'A'], ['A', 'Missing']]) {
      const result = planRoute(...endpoints, algorithm, graph);
      assert.equal(result.found, false);
      assert.deepEqual(result.path, []);
    }
  }
});

test('Zero-weight cycles terminate with valid paths', () => {
  const graph = buildNetwork([{ line: 'Yellow', segments: [segment('A', 'B', 0), segment('B', 'C', 0), segment('A', 'C', 1)] }]);
  for (const algorithm of Object.keys(ALGORITHMS)) validatePath(graph, planRoute('A', 'C', algorithm, graph), 'A', 'C');
  assert.equal(planRoute('A', 'C', 'dijkstra', graph).totalDistance, 0);
});

test('Fare boundaries match the C++ demonstration rules', () => {
  for (const [km, fare] of [[0, 0], [0.1, 10], [2, 10], [2.000001, 20], [5, 20], [5.000001, 30], [12, 30], [12.000001, 40], [21, 40], [21.000001, 50], [32, 50], [32.000001, 60]]) assert.equal(calculateFare(km), fare);
});

test('Dropdown search supports all stations, casing, spacing, partial names and spelling suggestions', () => {
  assert.equal(suggestStations('').length, 40);
  assert.equal(resolveStation('  nEw   dELHi  '), 'New Delhi');
  assert.equal(suggestStations('Samaypur')[0].name, 'Samaypur Badli');
  assert.equal(suggestStations('rohini').length, 3);
  assert.equal(suggestStations('Rajv Chowk')[0].name, 'Rajiv Chowk');
  assert.deepEqual(suggestStations('zzzzzzzzzzzzzz'), []);
  assert.equal(resolveStation('Missing'), null);
});

test('Invalid network data is rejected and duplicate edges update both directions', () => {
  assert.throws(() => buildNetwork([{ line: 'Yellow', segments: [segment('A', 'B', -1)] }]));
  assert.throws(() => buildNetwork([{ line: 'Yellow', segments: [segment('A', 'A', 1)] }]));
  const graph = buildNetwork([{ line: 'Yellow', segments: [segment('A', 'B', 2), segment('B', 'A', 1)] }]);
  assert.equal(graph.edgeCount, 1);
  assert.equal(planRoute('A', 'B', 'dijkstra', graph).totalDistance, 1);
  assert.equal(planRoute('B', 'A', 'dijkstra', graph).totalDistance, 1);
});

test('All 1600 station pairs match independent Floyd-Warshall distance and hop references', () => {
  const names = [...network.stations.keys()];
  const index = new Map(names.map((name, i) => [name, i]));
  const distances = names.map(() => names.map(() => Infinity));
  const hops = names.map(() => names.map(() => Infinity));
  names.forEach((name, i) => {
    distances[i][i] = 0;
    hops[i][i] = 0;
    for (const edge of network.adjacency.get(name)) {
      distances[i][index.get(edge.destination)] = edge.distance;
      hops[i][index.get(edge.destination)] = 1;
    }
  });
  for (let k = 0; k < names.length; k++) for (let i = 0; i < names.length; i++) for (let j = 0; j < names.length; j++) {
    distances[i][j] = Math.min(distances[i][j], distances[i][k] + distances[k][j]);
    hops[i][j] = Math.min(hops[i][j], hops[i][k] + hops[k][j]);
  }
  names.forEach((from, i) => names.forEach((to, j) => {
    const results = compareRoutes(from, to);
    results.forEach(result => validatePath(network, result, from, to));
    assert.ok(Math.abs(results[0].totalDistance - distances[i][j]) < 1e-8, `${from} -> ${to}`);
    assert.equal(results[1].totalStops, hops[i][j]);
  }));
});
