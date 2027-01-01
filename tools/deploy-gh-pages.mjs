// 把 dist/ 发布到 gh-pages 分支（GitHub Pages 设为 branch 部署时使用）。
// 用法：node tools/deploy-gh-pages.mjs
// 不需要 workflow 权限的 token；用本机 git 凭据推送。需要先 npm install / npm run build（脚本会自动 build）。
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const repo = path.resolve(import.meta.dirname, '..');
const run = (args, cwd = repo) => execFileSync('git', args, { cwd, stdio: 'inherit' });
const npm = process.platform === 'win32' ? 'npm.cmd' : 'npm';

if (!fs.existsSync(path.join(repo, 'dist', 'index.html'))) {
  console.log('dist/ not found, building...');
  execFileSync(npm, ['run', 'build'], { cwd: repo, stdio: 'inherit' });
}

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'gh-pages-'));
try {
  // 清理上一次遗留的本地 gh-pages 分支与 worktree
  try { run(['worktree', 'remove', '--force', tmp]); } catch {}
  try { run(['branch', '-D', 'gh-pages']); } catch {}
  run(['worktree', 'add', '--orphan', '-b', 'gh-pages', tmp]);
  // 复制构建产物
  fs.cpSync(path.join(repo, 'dist'), tmp, { recursive: true });
  fs.writeFileSync(path.join(tmp, '.nojekyll'), '');
  run(['add', '-A'], tmp);
  run(['commit', '-q', '-m', 'Deploy site ' + new Date().toISOString()], tmp);
  run(['push', '-f', 'origin', 'gh-pages'], tmp);
  console.log('gh-pages pushed. Pages URL: https://dannyparticle.github.io/spice-and-wolf/');
} finally {
  try { run(['worktree', 'remove', '--force', tmp]); } catch {}
  try { fs.rmSync(tmp, { recursive: true, force: true }); } catch {}
  try { run(['branch', '-D', 'gh-pages']); } catch {}
}
