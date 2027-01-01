// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import { novelSidebar } from './src/data/novels.mjs';

// 部署为项目页：https://dannyparticle.github.io/spice-and-wolf/
// 如果以后改仓库名（或换成自定义域名），改这里的 base，并重新运行 tools/build_content.py
//（正文里图片/下载链接带 base 前缀）。
const base = '/spice-and-wolf/';

export default defineConfig({
  site: 'https://dannyparticle.github.io',
  base,
  integrations: [
    starlight({
      title: '狼与香辛料 · 狼与羊皮纸',
      description:
        '支仓冻砂《狼与香辛料》《狼与羊皮纸（新说）》简体中文在线阅读 —— EPUB 整理，插图原位。',
      defaultLocale: 'root',
      locales: {
        root: { label: '简体中文', lang: 'zh-CN' },
      },
      customCss: ['./src/styles/custom.css'],
      components: {
        // 顶栏：字体 / 简繁 / 字号 切换
        ThemeSelect: './src/components/overrides/ThemeSelect.astro',
        // 页脚：免责声明 + 图片点击放大脚本
        Footer: './src/components/overrides/Footer.astro',
      },
      // 字体（复制自个人站的自托管字体）
      head: [
        {
          tag: 'link',
          attrs: { rel: 'stylesheet', href: base + 'fonts/sliced.css' },
        },
        {
          tag: 'link',
          attrs: { rel: 'stylesheet', href: base + 'fonts/site-fonts.css' },
        },
        {
          // 首屏前写入上次选择的字体与字号，避免闪烁
          tag: 'script',
          attrs: { is: 'inline' },
          content:
            "(function(){try{" +
            "var f=localStorage.getItem('site-font');if(f&&['wenkai','misans','harmonyos','noto-serif'].indexOf(f)>=0)document.documentElement.dataset.font=f;" +
            "var s=localStorage.getItem('site-size');if(s&&['small','big','huge'].indexOf(s)>=0)document.documentElement.dataset.size=s;" +
            "}catch(e){}})();",
        },
      ],
      // 由 tools/build_content.py 生成（src/data/novels.mjs）
      sidebar: novelSidebar,
      tableOfContents: { minHeadingLevel: 2, maxHeadingLevel: 2 },
      pagination: true,
    }),
  ],
});
