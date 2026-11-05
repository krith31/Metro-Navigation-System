import { ALGORITHMS, LINE_COLORS, network, compareRoutes, resolveStation, suggestStations, normalize } from './routing.js';

const form = document.getElementById('route-form');
const sourceInput = document.getElementById('source');
const destinationInput = document.getElementById('destination');
const resultPanel = document.getElementById('result-panel');
const resultContent = document.getElementById('result-content');
const comparisonPanel = document.getElementById('comparison-panel');
const comparisonBody = document.getElementById('comparison-body');
const emptyState = document.getElementById('empty-state');
const announcement = document.getElementById('route-announcement');
const errorMessage = document.getElementById('form-error');
const state = { algorithm: 'dijkstra', results: null, source: '', destination: '' };
const choosers = [];
const escape = value => String(value).replace(/[&<>"']/g, character => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[character]));
const color = line => LINE_COLORS[line] ?? '#78909c';
const distance = value => value.toFixed(2);

function linePill(line) {
  return `<span class="line-pill" style="--line-color:${color(line)}"><span class="line-dot" aria-hidden="true"></span>${escape(line)}</span>`;
}

function clearError() {
  errorMessage.hidden = true;
  sourceInput.removeAttribute('aria-invalid');
  destinationInput.removeAttribute('aria-invalid');
}

function invalidate() {
  clearError();
  state.results = null;
  resultPanel.hidden = true;
  comparisonPanel.hidden = true;
  emptyState.hidden = false;
}

class StationChooser {
  constructor(input) {
    this.input = input;
    this.dropdown = document.getElementById(`${input.id}-dropdown`);
    this.list = document.getElementById(`${input.id}-options`);
    this.caption = document.getElementById(`${input.id}-caption`);
    this.suggestions = [];
    this.active = -1;
    input.addEventListener('focus', () => this.open());
    input.addEventListener('input', () => { invalidate(); this.active = -1; this.open(); });
    input.addEventListener('keydown', event => this.keydown(event));
    input.addEventListener('blur', () => setTimeout(() => this.close(), 100));
    this.list.addEventListener('pointerdown', event => event.preventDefault());
    this.list.addEventListener('click', event => {
      const item = event.target.closest('[data-station]');
      if (item) this.select(item.dataset.station);
    });
    this.list.addEventListener('pointermove', event => {
      const item = event.target.closest('[data-index]');
      if (item) this.setActive(Number(item.dataset.index), false);
    });
  }
  open() {
    for (const chooser of choosers) if (chooser !== this) chooser.close();
    this.suggestions = suggestStations(this.input.value);
    const query = normalize(this.input.value);
    const isFuzzy = query && !this.suggestions.some(station => normalize(station.name).includes(query));
      this.caption.textContent = !this.suggestions.length ? 'No matching stations' : isFuzzy ? 'Did you mean one of these stations?' : `${this.suggestions.length} ${this.suggestions.length === 1 ? 'station' : 'stations'} · choose a name`;
    this.list.innerHTML = this.suggestions.length ? this.suggestions.map((station, index) => `
      <li class="station-option" role="option" id="${this.input.id}-option-${index}" aria-selected="false" data-index="${index}" data-station="${escape(station.name)}">
        <span class="option-name">${escape(station.name)}</span><span class="option-lines" aria-label="${escape(station.lines.join(', '))}">${station.lines.map(line => `<i class="line-dot" style="--line-color:${color(line)}" aria-hidden="true"></i>`).join('')}</span>
      </li>`).join('') : '<li class="dropdown-empty" role="presentation">No matching station. Clear the field to browse all 40 stations.</li>';
    this.dropdown.hidden = false;
    this.input.setAttribute('aria-expanded', 'true');
    this.setActive(-1, false);
  }
  close() {
    this.dropdown.hidden = true;
    this.input.setAttribute('aria-expanded', 'false');
    this.input.removeAttribute('aria-activedescendant');
    this.active = -1;
  }
  setActive(index, scroll = true) {
    this.active = index;
    [...this.list.querySelectorAll('[role="option"]')].forEach((item, i) => item.setAttribute('aria-selected', String(index === i)));
    if (index < 0) { this.input.removeAttribute('aria-activedescendant'); return; }
    const active = document.getElementById(`${this.input.id}-option-${index}`);
    if (!active) return;
    this.input.setAttribute('aria-activedescendant', active.id);
    if (scroll) active.scrollIntoView({ block: 'nearest' });
  }
  select(name) {
    this.input.value = name;
    invalidate();
    this.input.focus({ preventScroll: true });
    this.close();
  }
  keydown(event) {
    if (event.key === 'Escape') { this.close(); event.preventDefault(); return; }
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      if (this.dropdown.hidden) this.open();
      if (!this.suggestions.length) return;
      const delta = event.key === 'ArrowDown' ? 1 : -1;
      this.setActive((this.active + delta + this.suggestions.length) % this.suggestions.length);
    } else if (event.key === 'Enter' && !this.dropdown.hidden && this.active >= 0) {
      event.preventDefault();
      this.select(this.suggestions[this.active].name);
    } else if (event.key === 'Tab') this.close();
  }
}

choosers.push(new StationChooser(sourceInput), new StationChooser(destinationInput));
document.addEventListener('pointerdown', event => {
  for (const chooser of choosers) if (!chooser.input.closest('.station-field').contains(event.target)) chooser.close();
});

function resolveInput(input) {
  const exact = resolveStation(input.value);
  if (exact) return exact;
  const query = normalize(input.value);
  const matches = query ? [...network.stations.keys()].filter(name => normalize(name).includes(query)) : [];
  return matches.length === 1 ? matches[0] : null;
}

function plan() {
  clearError();
  const source = resolveInput(sourceInput);
  const destination = resolveInput(destinationInput);
  if (!source || !destination) {
    const invalid = !source ? sourceInput : destinationInput;
    const position = !source ? 'starting' : 'destination';
    const empty = !normalize(invalid.value);
    errorMessage.textContent = empty ? `Choose a ${position} station to continue.` : `Choose a ${position} station from the suggestions so we know exactly which station you mean.`;
    errorMessage.hidden = false;
    invalid.setAttribute('aria-invalid', 'true');
    invalid.focus({ preventScroll: true });
    choosers.find(item => item.input === invalid).open();
    return false;
  }
  sourceInput.value = source;
  destinationInput.value = destination;
  state.source = source;
  state.destination = destination;
  state.results = compareRoutes(source, destination);
  for (const chooser of choosers) chooser.close();
  render();
  return true;
}

form.addEventListener('submit', event => { event.preventDefault(); plan(); });
form.addEventListener('change', event => {
  if (event.target.name !== 'algorithm') return;
  state.algorithm = event.target.value;
  if (state.results) render();
});

document.getElementById('swap').addEventListener('click', () => {
  [sourceInput.value, destinationInput.value] = [destinationInput.value, sourceInput.value];
  invalidate();
  if (resolveInput(sourceInput) && resolveInput(destinationInput)) plan();
});

const examples = {
  same: ['New Delhi', 'Patel Chowk'],
  transfer: ['New Delhi', 'Barakhamba Road'],
  compare: ['Kashmere Gate', 'Mandi House'],
};
document.querySelectorAll('[data-example]').forEach(button => {
  button.addEventListener('click', () => {
    [sourceInput.value, destinationInput.value] = examples[button.dataset.example];
    state.algorithm = 'dijkstra';
    form.elements.algorithm.value = 'dijkstra';
    plan();
  });
});

comparisonBody.addEventListener('click', event => {
  const button = event.target.closest('[data-algorithm]');
  if (!button) return;
  state.algorithm = button.dataset.algorithm;
  form.elements.algorithm.value = state.algorithm;
  render();
});

function insightFor(result) {
  if (!result.totalStops) return ['You’re already at your destination.', 'The journey has one station, zero connections, zero estimated time and no line change.'];
  if (!result.interchanges.length) {
    const line = result.segments[0]?.line;
    const passesInterchange = result.path.some(name => network.stations.get(name).isInterchange);
    return [line ? `Stay on the ${line} line.` : 'No line change inferred for this path.',
      passesInterchange ? 'Some stations on this path are interchanges, but you stay on the same line. An interchange offers a choice; it does not always require a change.' : 'The selected path keeps you on a continuous line, so there is no need to change lines.'];
  }
  return [`${result.interchanges.length} ${result.interchanges.length === 1 ? 'line change' : 'line changes'} along the way.`,
    `Change at ${result.interchanges.join(' and ')}. A transfer is recorded when the next part of your journey needs a different line.`];
}

function render() {
  const result = state.results.find(item => item.algorithm === state.algorithm);
  if (!result.found) {
    errorMessage.textContent = 'No connecting route was found in this sample network.';
    errorMessage.hidden = false;
    return;
  }
  const algorithm = ALGORITHMS[state.algorithm];
  const changeCount = result.interchanges.length;
  const [insightTitle, insightBody] = insightFor(result);
  const stations = result.path.map((name, index) => {
    const station = network.stations.get(name);
    const before = result.segments[index - 1];
    const after = result.segments[index];
    const endpoint = index === 0 || index === result.path.length - 1;
    const transfer = result.interchanges.includes(name);
    const label = index === 0 ? (result.totalStops ? 'Start' : 'Start & finish') : index === result.path.length - 1 ? 'Arrive' : '';
    return `<li class="route-stop ${endpoint ? 'is-endpoint' : ''}" style="--stop-color:${color(after?.line ?? before?.line)};--segment-color:${color(after?.line)}">
      <div class="stop-top"><span class="stop-name">${escape(name)}</span>${label ? `<span class="endpoint-label">${label}</span>` : ''}${station.isInterchange ? '<span class="interchange-label">Interchange station</span>' : ''}</div>
      <div class="stop-lines" aria-label="Lines at ${escape(name)}">${station.lines.map(linePill).join('')}</div>
      ${transfer ? `<div class="transfer-notice"><span aria-hidden="true">⇄</span> Change ${escape(before?.line ?? 'line')} → ${escape(after?.line ?? 'line')} here</div>` : ''}
      ${after ? `<div class="stop-leg"><span>${distance(after.distance)} km</span><i class="leg-separator" aria-hidden="true"></i><span>${after.time} min</span><i class="leg-separator" aria-hidden="true"></i><span>${escape(after.line ?? 'Unspecified')} line</span></div>` : ''}
    </li>`;
  }).join('');
  resultContent.innerHTML = `<div class="result-topline"><span class="result-kicker"><span aria-hidden="true">↗</span> YOUR ${escape(algorithm.name)} ROUTE</span><span class="route-status"><span class="status-dot" aria-hidden="true"></span>${changeCount} line ${changeCount === 1 ? 'change' : 'changes'}</span></div>
    <h2 class="result-title" id="result-title"><span>${escape(state.source)}</span><span class="route-arrow" aria-hidden="true">→</span><span>${escape(state.destination)}</span></h2>
    <p class="goal-description">${escape(algorithm.goal)}</p>
    <div class="metrics-grid" aria-label="Journey totals">
      <div class="metric ${state.algorithm === 'dijkstra' ? 'is-priority' : ''}"><span class="metric-label">Total distance</span><div class="metric-value">${distance(result.totalDistance)}<small>km</small></div><div class="metric-note">Sum of journey legs</div></div>
      <div class="metric ${state.algorithm === 'bfs' ? 'is-priority' : ''}"><span class="metric-label">Stops / hops</span><div class="metric-value">${result.totalStops}</div><div class="metric-note">Connections travelled</div></div>
      <div class="metric"><span class="metric-label">Estimated time</span><div class="metric-value">${result.totalTime}<small>min</small></div><div class="metric-note">Stored times, added up</div></div>
      <div class="metric"><span class="metric-label">Sample fare</span><div class="metric-value">₹${result.fare}</div><div class="metric-note">Demonstration slabs</div></div>
    </div>
    <div class="journey-heading"><h3>Your journey, station by station</h3><span class="journey-meta">${result.path.length} ${result.path.length === 1 ? 'station' : 'stations'} · ${result.totalStops} ${result.totalStops === 1 ? 'connection' : 'connections'}</span></div>
    <ol class="route-list" aria-label="Stations on the selected route">${stations}</ol>
    <div class="insight"><svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="m6 12 4 4 8-8" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/><circle cx="12" cy="12" r="9" stroke="currentColor" stroke-width="1.4"/></svg><div><h4>${escape(insightTitle)}</h4><p>${escape(insightBody)}</p></div></div>
    ${result.segments.length ? `<details class="leg-details"><summary>Where do the distance and time totals come from?</summary><table class="leg-table"><thead><tr><th scope="col">Connection</th><th scope="col">Distance</th><th scope="col">Stored time</th></tr></thead><tbody>${result.segments.map(segment => `<tr><td>${escape(segment.from)} → ${escape(segment.to)}</td><td>${distance(segment.distance)} km</td><td>${segment.time} min</td></tr>`).join('')}<tr><td><strong>Total</strong></td><td><strong>${distance(result.totalDistance)} km</strong></td><td><strong>${result.totalTime} min</strong></td></tr></tbody></table></details>` : ''}`;
  comparisonBody.innerHTML = state.results.map(item => `<tr class="${item.algorithm === state.algorithm ? 'selected' : ''}"><th scope="row"><button class="compare-algorithm" type="button" data-algorithm="${item.algorithm}" aria-label="View ${ALGORITHMS[item.algorithm].name} route" aria-pressed="${item.algorithm === state.algorithm}"><span class="algorithm-dot" aria-hidden="true"></span>${ALGORITHMS[item.algorithm].name}${item.algorithm === state.algorithm ? '<span class="selected-label">Selected</span>' : ''}</button></th><td>${distance(item.totalDistance)} km</td><td>${item.totalStops}</td><td>${item.totalTime} min</td><td>${item.interchanges.length}</td></tr>`).join('');
  resultPanel.hidden = false;
  comparisonPanel.hidden = false;
  emptyState.hidden = true;
  announcement.textContent = `${algorithm.name}: ${state.source} to ${state.destination}, ${distance(result.totalDistance)} kilometers, ${result.totalStops} connections and ${changeCount} line changes.`;
}

plan();
