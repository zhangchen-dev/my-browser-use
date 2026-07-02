import json
from pathlib import Path


def build_interactions_js(interactions: list[dict]) -> str:
    """生成 interactions.js 脚本，在离线页面中绑定交互补丁。"""
    payload = json.dumps(interactions, ensure_ascii=False, indent=2)
    return f"""(() => {{
  const INTERACTIONS = {payload};

  function applyPatch(patch) {{
    const el = document.querySelector(`[data-export-id="${{patch.id}}"]`);
    if (!el) return;
    if (patch.classList) {{
      el.className = patch.classList.join(' ');
    }}
    if (patch.attrs) {{
      Object.entries(patch.attrs).forEach(([key, value]) => {{
        if (value === '' || value == null) {{
          el.removeAttribute(key);
        }} else {{
          el.setAttribute(key, value);
        }}
      }});
    }}
    if (patch.innerHTML !== undefined) {{
      el.innerHTML = patch.innerHTML;
    }}
  }}

  function applyInteraction(interaction) {{
    (interaction.patch || []).forEach(applyPatch);
  }}

  function bindTriggers() {{
    INTERACTIONS.forEach((item, index) => {{
      const el = document.querySelector(item.trigger);
      if (!el) return;
      el.setAttribute('data-export-trigger', String(index));
      el.style.cursor = 'pointer';
      el.addEventListener('click', (event) => {{
        if (el.tagName === 'A') {{
          event.preventDefault();
        }}
        applyInteraction(item);
      }});
    }});
  }}

  if (document.readyState === 'loading') {{
    document.addEventListener('DOMContentLoaded', bindTriggers);
  }} else {{
    bindTriggers();
  }}
}})();
"""


def write_interactions_js(output_dir: Path, interactions: list[dict]) -> Path:
    """将交互补丁写入 output_dir/interactions.js。"""
    path = output_dir / 'interactions.js'
    path.write_text(build_interactions_js(interactions), encoding='utf-8')
    return path