// Keep the participant page independent of the overview, report and saved feedback.
const button = document.querySelector('button');
const status = document.querySelector('[role=status]');
const words = {
  en: {play: 'Start playtest', opened: 'Game launched.', error: 'Unable to start. Ask the organizer to refresh the overview and check the link, then reload.'},
  'zh-CN': {play: '开始试玩', opened: '游戏已启动。', error: '暂时无法启动。请让组织者更新总览摘要并核对链接，再刷新本页。'}
};
let copy = words[navigator.language] || words.en;

async function start() {
  const key = location.hash.slice(1);
  const response = await fetch('/api/playtest?' + new URLSearchParams({key}));
  if (!response.ok) throw Error();
  const entry = await response.json();
  document.documentElement.lang = entry.language;
  copy = words[entry.language];
  button.textContent = copy.play;
  button.hidden = false;
  button.addEventListener('click', async () => {
    button.disabled = true;
    try {
      const result = await fetch('/api/launch', {
        method: 'POST',
        headers: {'Content-Type': 'application/json', 'X-Gamecaden-Token': entry.token},
        body: JSON.stringify({tool: 'play', id: entry.id, revision: entry.revision})
      });
      if (!result.ok) throw Error();
      const {url} = await result.json();
      if (url) {
        const destination = new URL(url);
        if (!['http:', 'https:'].includes(destination.protocol)) throw Error();
        location.replace(destination.href);
      } else {
        status.textContent = copy.opened;
      }
    } catch {
      status.textContent = copy.error;
    }
  });
}

window.addEventListener('hashchange', () => location.reload());
start().catch(() => { status.textContent = copy.error; });
