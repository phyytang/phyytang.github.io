"""将课程讲义、使用的配图和配套程序写入网站。"""
import json
import re
import shutil
from datetime import datetime
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

COURSE = 'computational-physics'
CHAPTERS = [
    ('偏微分方程', '偏微分方程.md'),
    ('有限差分法', '有限差分法.md'),
    ('有限元方法', '有限元方法.md'),
    ('分子动力学', '分子动力学.md'),
    ('密度泛函理论', '密度泛函理论.md'),
    ('量子蒙特卡洛模拟', '量子蒙特卡洛模拟.md'),
    ('贝叶斯参数估计', '贝叶斯/贝叶斯参数估计.md'),
    ('数值相对论', '数值相对论.md'),
]


def prepare(root, source, catalog_root=None):
    catalog = json.loads(((catalog_root or root) / 'materials.json').read_text())
    course = next(c for c in catalog['courses'] if c['id'] == COURSE)
    course.pop('status', None)
    course.pop('emptyMessage', None)
    course['description'] = '从弦的振动与热传导出发，学习数值求解、多体模拟、贝叶斯参数估计与数值相对论。'
    old = {item['file']: item for item in course['materials']}
    expected = {'materials/Computation/' + filename for _, filename in CHAPTERS}
    if old.keys() - expected or any(item.get('available') is False for item in old.values()):
        raise ValueError('计算物理目录或开放状态已变化，请核对后再同步。')
    course['materials'] = []
    dest = root / 'materials/Computation'
    experiments = set()
    for num, (title, filename) in enumerate(CHAPTERS, 1):
        src = source / filename
        if not src.read_text().strip():
            raise ValueError(f"讲义为空：{filename}")
        target = dest / filename
        target.parent.mkdir(parents=True, exist_ok=True)
        md = re.sub(r'^<style>.*?</style>\s*', '', src.read_text(), flags=re.S)
        md = re.sub(r'^# .*', '# ' + title, md, count=1, flags=re.M)
        md = re.sub(r'\[(本章程序目录|配套程序)\]\(\./code/\w+/\)', r'[\1](./实验程序.zip)', md)
        for link, image in re.findall(r'\]\(([^)]+)\)|src="([^"]+)"', md):
            name = link or image
            if name.startswith(('http:', 'https:', '#')) or name.endswith(('.md', '.zip')):
                continue
            asset = (src.parent / name).resolve()
            rel = asset.relative_to(source)
            if asset.suffix not in ('.png', '.csv', '.py', '.txt') or not asset.stat().st_size:
                raise ValueError(rel)
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(asset, dest / rel)
            if asset.suffix != '.png':
                experiments.add(rel)
        archive = '../实验程序.zip' if num == 7 else './实验程序.zip'
        md += f'\n\n[下载全套实验程序与数据（ZIP）]({archive})\n'
        path = target.relative_to(root).as_posix()
        entry = old.get(path, {}).copy()
        if not target.exists() or target.read_text() != md or not entry.get('updated'):
            entry['updated'] = datetime.fromtimestamp(src.stat().st_mtime).date().isoformat()
        target.write_text(md)
        entry.update(number=num, title=title, file=path)
        course['materials'].append(entry)
    with ZipFile(dest / '实验程序.zip', 'w', ZIP_DEFLATED) as z:
        for rel in sorted(experiments):
            z.writestr(ZipInfo(rel.as_posix()), (source / rel).read_bytes(), ZIP_DEFLATED)
        for data in sorted((source / 'figures/qmc').glob('*.dat')):
            z.writestr(ZipInfo(data.relative_to(source).as_posix()), data.read_bytes(), ZIP_DEFLATED)
    (root / 'materials.json').write_text(json.dumps(catalog, ensure_ascii=False, indent=2) + '\n')
