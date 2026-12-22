"""Package a verified standalone snapshot for sharing; verify CRC and exact extracted bytes."""
import argparse, hashlib, json, pathlib, tempfile, zipfile


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--html', type=pathlib.Path, required=True)
    p.add_argument('--zip', dest='zip_path', type=pathlib.Path, required=True)
    p.add_argument('--expected-sha256')
    p.add_argument('--scratch', type=pathlib.Path, required=True)
    args = p.parse_args()
    source = args.html.resolve(strict=True)
    digest = sha(source)
    if args.expected_sha256 and digest != args.expected_sha256:
        raise RuntimeError('Source HTML differs from the verified artifact')
    target = args.zip_path.resolve()
    if target.exists():
        raise FileExistsError('Refuse to overwrite an existing sharing package: ' + str(target))
    target.parent.mkdir(parents=True, exist_ok=True)
    args.scratch.mkdir(parents=True, exist_ok=True)
    readme = ('离线网页打开说明\r\n\r\n'
        '1. 请先把ZIP完整解压到一个普通文件夹，不要直接在压缩软件内预览。\r\n'
        '2. 用电脑上的Edge或Chrome打开“' + source.name + '”。\r\n'
        '3. 这是自包含网页，视频、声音、图片、弹幕和评论已内嵌；断网也可使用。\r\n'
        '4. 首次加载较大的网页需要等待。网页无需安装软件或启动服务器。\r\n'
        '5. 点击评论的发布时间，可看精确时间、评论ID、用户ID和主子关联；楼中楼可展开翻页。\r\n'
        '6. 此页是只读快照，不会向B站发送点赞、关注、评论或弹幕；推荐视频仅保留封面文字。\r\n'
        '7. 原网页样式已保留，动态弹幕排轨等采用本地重放，不承诺逐像素一致。\r\n'
        '8. 已验证桌面Edge/Chrome；手机、微信内置浏览器和在线网盘预览可能无法播放，请先下载解压后打开。\r\n\r\n'
        '网页SHA256：' + digest + '\r\n')
    with zipfile.ZipFile(target, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(source, source.name)
        z.writestr('先看这里_打开说明.txt', readme.encode('utf-8-sig'))
    with zipfile.ZipFile(target) as z:
        bad = z.testzip()
        if bad:
            raise RuntimeError('ZIP CRC failure: ' + bad)
        with tempfile.TemporaryDirectory(prefix='bili_zip_check_', dir=args.scratch) as d:
            z.extractall(d)
            extracted = pathlib.Path(d) / source.name
            if sha(extracted) != digest:
                raise RuntimeError('Extracted HTML hash mismatch')
        entries = z.namelist()
    print(json.dumps({'zip': str(target), 'bytes': target.stat().st_size,
                      'MiB': round(target.stat().st_size / 1024**2, 2),
                      'entries': entries, 'crc_ok': True,
                      'extracted_html_sha256': digest, 'source_sha256': digest,
                      'extracted_bytes_match': True}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
