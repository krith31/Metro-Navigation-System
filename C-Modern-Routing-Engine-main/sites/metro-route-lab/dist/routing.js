import { NETWORK_DATA } from './network-data.js';

export const ALGORITHMS = {
  dijkstra: { name: 'Dijkstra', label: 'Shortest distance', goal: 'Minimizes the total kilometers travelled.' },
  bfs: { name: 'BFS', label: 'Fewest stops', goal: 'Minimizes connections travelled, regardless of distance.' },
  dfs: { name: 'DFS', label: 'Explore a path', goal: 'Explores one branch deeply. The result is not guaranteed to be shortest.' },
};

export const LINE_COLORS = {
  Yellow: '#9b7800', Blue: '#2869cf', Red: '#cc4242', Green: '#247b51', Violet: '#8052b8',
};

export function buildNetwork(groups = NETWORK_DATA) {
  const stations = new Map();
  const adjacency = new Map();
  let edgeCount = 0;
  for (const { line, segments } of groups) {
    for (const segment of segments) {
      const { from, to, distance, time } = segment;
      if (!line?.trim() || !from?.trim() || !to?.trim() || from === to ||
          !Number.isFinite(distance) || distance < 0 || !Number.isInteger(time) || time < 0) {
        throw new Error('Invalid network connection.');
      }
      for (const name of [from, to]) {
        if (!stations.has(name)) {
          stations.set(name, { name, lines: [], isInterchange: false });
          adjacency.set(name, []);
        }
        const station = stations.get(name);
        if (!station.lines.includes(line)) station.lines.push(line);
        station.isInterchange = station.lines.length > 1;
      }
      const forward = adjacency.get(from).find(edge => edge.destination === to);
      if (forward) {
        Object.assign(forward, { distance, time });
        Object.assign(adjacency.get(to).find(edge => edge.destination === from), { distance, time });
      } else {
        adjacency.get(from).push({ destination: to, distance, time });
        adjacency.get(to).push({ destination: from, distance, time });
        edgeCount++;
      }
    }
  }
  return { stations, adjacency, edgeCount, lineNames: [...new Set(groups.map(group => group.line))] };
}

export const network = buildNetwork();

export function normalize(value) {
  return String(value).trim().toLowerCase().replace(/\s+/g, ' ');
}

export function resolveStation(value, graph = network) {
  const query = normalize(value);
  return [...graph.stations.keys()].find(name => normalize(name) === query) ?? null;
}

function editDistance(first, second) {
  let previous = Array.from({ length: second.length + 1 }, (_, index) => index);
  for (let i = 1; i <= first.length; i++) {
    const current = [i];
    for (let j = 1; j <= second.length; j++) {
      current[j] = Math.min(current[j - 1] + 1, previous[j] + 1,
        previous[j - 1] + (first[i - 1] === second[j - 1] ? 0 : 1));
    }
    previous = current;
  }
  return previous[second.length];
}

export function suggestStations(value, graph = network) {
  const query = normalize(value);
  const names = [...graph.stations.keys()].sort((a, b) => a.localeCompare(b));
  const matches = names.filter(name => normalize(name).includes(query));
  if (matches.length) return matches.map(name => graph.stations.get(name));
  const threshold = Math.max(2, Math.floor(query.length / 3));
  return names.map(name => ({ name, score: editDistance(query, normalize(name)) }))
    .filter(item => item.score <= threshold)
    .sort((a, b) => a.score - b.score || a.name.localeCompare(b.name))
    .slice(0, 5).map(item => graph.stations.get(item.name));
}

class MinHeap {
  values = [];
  before(a, b) { return a.cost < b.cost || (a.cost === b.cost && a.name < b.name); }
  push(value) {
    const values = this.values;
    values.push(value);
    let index = values.length - 1;
    while (index > 0) {
      const parent = Math.floor((index - 1) / 2);
      if (!this.before(values[index], values[parent])) break;
      [values[index], values[parent]] = [values[parent], values[index]];
      index = parent;
    }
  }
  pop() {
    const values = this.values;
    const first = values[0];
    const last = values.pop();
    if (values.length) {
      values[0] = last;
      let index = 0;
      while (true) {
        let smallest = index;
        for (const child of [index * 2 + 1, index * 2 + 2]) {
          if (child < values.length && this.before(values[child], values[smallest])) smallest = child;
        }
        if (smallest === index) break;
        [values[index], values[smallest]] = [values[smallest], values[index]];
        index = smallest;
      }
    }
    return first;
  }
  get size() { return this.values.length; }
}

function reconstruct(parent, source, destination) {
  const path = [destination];
  while (path[path.length - 1] !== source) {
    const previous = parent.get(path[path.length - 1]);
    if (previous === undefined) return [];
    path.push(previous);
  }
  return path.reverse();
}

export function calculateFare(distance) {
  if (distance === 0) return 0;
  const index = [2, 5, 12, 21, 32].findIndex(limit => distance <= limit + 1e-9);
  return index < 0 ? 60 : (index + 1) * 10;
}

function inferLines(graph, path) {
  const lines = Array(Math.max(0, path.length - 1)).fill(null);
  const interchanges = [];
  let possible = [];
  let block = [];
  function finishBlock() {
    for (const index of block) lines[index] = possible[0] ?? null;
    block = [];
  }
  for (let i = 0; i < path.length - 1; i++) {
    const available = graph.stations.get(path[i]).lines.filter(line => graph.stations.get(path[i + 1]).lines.includes(line));
    if (!available.length) {
      finishBlock();
      possible = [];
    } else if (!possible.length) {
      possible = available;
      block = [i];
    } else {
      const continuing = possible.filter(line => available.includes(line));
      if (!continuing.length) {
        finishBlock();
        interchanges.push(path[i]);
        possible = available;
        block = [i];
      } else {
        possible = continuing;
        block.push(i);
      }
    }
  }
  finishBlock();
  return { lines, interchanges };
}

function buildResult(graph, path, algorithm) {
  const result = { algorithm, found: path.length > 0, path, totalDistance: 0, totalTime: 0,
    totalStops: Math.max(0, path.length - 1), fare: 0, interchanges: [], segments: [] };
  if (!result.found) return result;
  const inferred = inferLines(graph, path);
  result.interchanges = inferred.interchanges;
  for (let i = 1; i < path.length; i++) {
    const edge = graph.adjacency.get(path[i - 1]).find(item => item.destination === path[i]);
    result.segments.push({ from: path[i - 1], to: path[i], distance: edge.distance, time: edge.time, line: inferred.lines[i - 1] });
    result.totalDistance += edge.distance;
    result.totalTime += edge.time;
  }
  result.fare = calculateFare(result.totalDistance);
  return result;
}

export function planRoute(source, destination, algorithm = 'dijkstra', graph = network) {
  if (!Object.hasOwn(ALGORITHMS, algorithm)) throw new Error('Unknown routing algorithm.');
  if (!graph.stations.has(source) || !graph.stations.has(destination)) return buildResult(graph, [], algorithm);
  const parent = new Map();
  if (algorithm === 'dijkstra') {
    const distances = new Map([...graph.stations.keys()].map(name => [name, Infinity]));
    const pending = new MinHeap();
    distances.set(source, 0);
    pending.push({ name: source, cost: 0 });
    while (pending.size) {
      const { name, cost } = pending.pop();
      if (cost > distances.get(name)) continue;
      if (name === destination) return buildResult(graph, reconstruct(parent, source, destination), algorithm);
      for (const edge of graph.adjacency.get(name)) {
        const candidate = cost + edge.distance;
        if (candidate < distances.get(edge.destination)) {
          distances.set(edge.destination, candidate);
          parent.set(edge.destination, name);
          pending.push({ name: edge.destination, cost: candidate });
        }
      }
    }
  } else if (algorithm === 'bfs') {
    const queue = [source];
    const visited = new Set([source]);
    let next = 0;
    while (next < queue.length) {
      const name = queue[next++];
      if (name === destination) return buildResult(graph, reconstruct(parent, source, destination), algorithm);
      for (const edge of graph.adjacency.get(name)) {
        if (!visited.has(edge.destination)) {
          visited.add(edge.destination);
          parent.set(edge.destination, name);
          queue.push(edge.destination);
        }
      }
    }
  } else {
    const stack = [{ name: source, next: 0 }];
    const visited = new Set([source]);
    while (stack.length) {
      const current = stack[stack.length - 1];
      if (current.name === destination) return buildResult(graph, reconstruct(parent, source, destination), algorithm);
      const neighbors = graph.adjacency.get(current.name);
      if (current.next === neighbors.length) { stack.pop(); continue; }
      const neighbor = neighbors[current.next++].destination;
      if (!visited.has(neighbor)) {
        visited.add(neighbor);
        parent.set(neighbor, current.name);
        stack.push({ name: neighbor, next: 0 });
      }
    }
  }
  return buildResult(graph, [], algorithm);
}

export function compareRoutes(source, destination, graph = network) {
  return Object.keys(ALGORITHMS).map(algorithm => planRoute(source, destination, algorithm, graph));
}
