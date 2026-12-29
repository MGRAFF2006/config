"""Private, offline roadmap body for the shared HTML report kit."""

from html import escape
import re


LANES = ("Now", "Next", "Later", "Recently finished")


def _item(row):
    url = row["url"]
    if not re.fullmatch(r"https://github\.com/[\w.-]+/[\w.-]+/(issues|pull)/[0-9]+", url):
        raise ValueError("Expected a GitHub issue or pull request link")
    repo = escape(row["repo"])
    flags = ""
    if row["blocked"]:
        flags += '<span class="rk-status" data-tone="danger">Blocked</span>'
    if row["stale"]:
        flags += '<span class="rk-status" data-tone="warning">Stale</span>'
    if row["conflict"]:
        flags += '<span class="rk-status" data-tone="info">Check status</span>'
    kind = ("Draft " if row["draft"] else "") + row["kind"]
    return f"""<li data-repo="{repo}">
      <div><a href="{escape(url)}" target="_blank" rel="noreferrer">{escape(row["title"])}</a>
        <div class="rk-caption">{repo} · {escape(kind)} #{int(row["number"])} · {escape(row["detail"])}</div>
      </div>
      <div class="item-info rk-caption">{flags}<time>{escape(row["updated"])}</time></div>
    </li>"""


def render(rows, generated, repositories):
    """Render linked, readable lists even when scripts are disabled."""
    options = "".join(f"<option>{escape(repo)}</option>" for repo in sorted(repositories))
    links, sections = [], []
    for index, name in enumerate(LANES, 1):
        items = [_item(row) for row in rows if row["lane"] == name]
        target = f"lane-{index}"
        links.append(f'<a href="#{target}" data-series="{index}">{name} <b>{len(items)}</b></a>')
        sections.append(f"""
          <section class="rk-section" data-series="{index}">
            <h2 tabindex="-1" id="{target}">{name} <small>{len(items)}</small></h2>
            <ul id="items-{index}">{"".join(items)}</ul>
            <p class="rk-caption" { "hidden" if items else "" }>No items here.</p>
            <button type="button" aria-controls="items-{index}" hidden></button>
          </section>""")
    return f"""{_STYLE}
    <div id="roadmap">
      <header class="rk-header">
        <h1>Project roadmap</h1>
        <p class="rk-caption">Private GitHub snapshot · <time>{escape(generated)}</time> · Sync every 30 minutes</p>
        <p hidden role="status" class="rk-callout" data-tone="warning">This copy is over an hour old. Check GitHub for recent changes.</p>
      </header>
      <form class="rk-controls" hidden>
        <label>Repository<select name="repo"><option value="">All repositories ({len(repositories)})</option>{options}</select></label>
        <label>Search<input type="search" name="query" placeholder="Title, #number, repository"></label>
        <button type="button" class="reset">Reset</button>
        <div class="attention">
          <button type="button" data-tone="danger" aria-pressed="false">Blocked <b></b></button>
          <button type="button" data-tone="warning" aria-pressed="false">Stale <b></b></button>
          <button type="button" data-tone="info" aria-pressed="false">Check status <b></b></button>
          <output aria-live="polite"></output>
        </div>
      </form>
      <nav aria-label="Roadmap sections">{"".join(links)}</nav>
      {"".join(sections)}
      <footer class="rk-section rk-caption">Stale reveals items hidden from Now and Next after 14 days without activity. Blocked includes inactive items.
      Check status flags conflicting plans or links. Recently finished covers 30 days. Open a title for the current GitHub record.</footer>
    </div>{_SCRIPT}"""


_STYLE = """<style>
#roadmap header [role=status] {color:var(--warning);margin-top:12px}
#roadmap form {display:grid;grid-template-columns:1fr 1fr auto;gap:12px}
#roadmap label {min-width:0}
#roadmap input,#roadmap select {width:100%;min-width:0;font-size:14px}
#roadmap .attention {grid-column:1/-1;display:flex;align-items:center;gap:8px;flex-wrap:wrap}
#roadmap .attention button {color:var(--rk-tone);font-size:13px}
#roadmap button[aria-pressed=true] {border-color:currentColor;background:var(--secondary)}
#roadmap button:hover {border-color:currentColor}
#roadmap output {margin-left:auto;color:var(--muted-foreground)}
#roadmap nav {display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-top:20px}
#roadmap nav a {display:flex;align-items:center;justify-content:space-between;gap:6px;padding:12px;
  color:inherit;background:var(--card);border-top:2px solid var(--rk-series);font-size:13px;text-decoration:none}
#roadmap nav a:hover,#roadmap li a:hover {text-decoration:underline}
#roadmap nav b {flex:none;white-space:nowrap;color:var(--rk-series);font-size:19px}
#roadmap h2 {scroll-margin:12px;margin:0}
#roadmap small {color:var(--rk-series);margin-left:4px}
#roadmap ul {list-style:none;padding:0}
#roadmap li {display:flex;overflow-wrap:anywhere;align-items:center;justify-content:space-between;gap:12px;
  margin:0;padding:12px 0;border-bottom:1px solid var(--border)}
#roadmap li a {font-weight:550;color:inherit;text-decoration:none}
#roadmap .item-info {display:flex;flex-wrap:wrap;gap:6px;align-items:center;justify-content:end}
#roadmap time {white-space:nowrap;margin-left:6px}
#roadmap section button,#roadmap section p {margin-top:12px;font-size:13px}
@media (max-width:760px) {
  #roadmap nav {grid-template-columns:1fr 1fr}
  #roadmap li {display:grid;gap:4px}
  #roadmap .item-info {justify-content:start}
  #roadmap time {margin:0}
}
@media (max-width:520px) {
  #roadmap form {grid-template-columns:1fr auto}
  #roadmap label:first-child {grid-column:1/-1}
  #roadmap nav a {padding:8px}
}
</style>"""


_SCRIPT = r"""<script>
(() => {
  const root = document.getElementById('roadmap');
  const timestamp = root.querySelector('header time').textContent;
  const sync = Date.parse(timestamp.replace(' ', 'T').replace(' CEST', '+02:00').replace(' CET', '+01:00'));
  function checkAge() {
    root.querySelector('header [role=status]').hidden = !(Date.now() - sync > 3600000);
  }
  checkAge();
  setInterval(checkAge, 60000);
  const form = root.querySelector('form');
  const filters = [...form.querySelectorAll('.attention button')];
  const counts = root.querySelectorAll('nav b');
  const groups = [...root.querySelectorAll('section')].map(section => ({
    section, button: section.querySelector('button'),
    items: [...section.querySelectorAll('li')].map(li => ({
      li, text: li.textContent.toLowerCase(),
      flags: filters.map(b => !!li.querySelector('[data-tone=' + b.dataset.tone + ']'))
    }))
  }));
  function filter() {
    const words = form.elements.query.value.trim().toLowerCase().split(/\s+/);
    const repo = form.elements.repo.value;
    const selected = filters.findIndex(b => b.ariaPressed === 'true');
    const totals = filters.map(() => 0);
    let total = 0;
    groups.forEach(({section, button, items}, index) => {
      const shown = [];
      for (const item of items) {
        const match = (!repo || item.li.dataset.repo === repo) && words.every(word => item.text.includes(word));
        if (match) item.flags.forEach((flag, i) => {if (flag) totals[i]++});
        const focus = selected < 0 ? !item.flags[1] : item.flags[selected];
        item.li.hidden = !match || !focus || shown.length >= 5;
        if (match && focus) shown.push(item.li);
      }
      total += shown.length;
      counts[index].textContent = section.querySelector('small').textContent = shown.length;
      section.querySelector('p').hidden = shown.length > 0;
      button.hidden = shown.length <= 5;
      if (button.hidden) return;
      button.textContent = 'Show ' + (shown.length - 5) + ' more';
      button.onclick = () => {
        shown.slice(5).forEach(li => {li.hidden = false});
        button.hidden = true;
        shown[5].querySelector('a').focus();
      };
    });
    filters.forEach((button, i) => {button.querySelector('b').textContent = totals[i]});
    form.querySelector('output').textContent = total ? total + (total === 1 ? ' item' : ' items') : 'No matches';
  }
  for (const button of filters) {
    button.onclick = () => {
      const active = button.ariaPressed === 'true';
      filters.forEach(b => {b.ariaPressed = 'false'});
      button.ariaPressed = String(!active);
      filter();
    };
  }
  form.oninput = filter;
  form.onsubmit = event => event.preventDefault();
  form.querySelector(".reset").onclick = () => {
    form.reset();
    filters.forEach(b => {b.ariaPressed = 'false'});
    filter();
  };
  form.hidden = false;
  filter();
})();
</script>"""
