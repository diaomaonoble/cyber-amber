"""Download media and merge segmented protobuf/XML danmaku using the selected capture."""
import json, xml.etree.ElementTree as ET
import collect_all as c


def main():
    c.dump(c.D/'视频元数据.json', c.B['video'])
    media = c.media()
    segmented = c.danmaku()
    rows = {str(d['id']): d for d in json.loads((c.D/'弹幕.json').read_text(encoding='utf-8'))}
    sources = [{'source':'segmented protobuf','count':len(rows)}]
    for i,url in enumerate([f'https://api.bilibili.com/x/v1/dm/list.so?oid={c.C}', f'https://comment.bilibili.com/{c.C}.xml']):
        response = c.S.get(url,headers=c.H,timeout=35)
        response.raise_for_status()
        (c.D/f'弹幕XML接口原响应_{i}.bin').write_bytes(response.content)
        if not response.content.lstrip().startswith((b'<?xml', b'<i')):
            sources.append({'url':url,'kind':'not XML','bytes':len(response.content)})
            continue
        root = ET.fromstring(response.content)
        count = 0
        for e in root.findall('d'):
            parts = e.get('p','').split(',')
            if len(parts) < 8:
                raise ValueError('Unexpected XML danmaku p field')
            d = {'id':parts[7],'idStr':parts[7],'progress':round(float(parts[0])*1000),
                 'mode':int(parts[1]),'fontsize':int(parts[2]),'color':int(parts[3]),
                 'ctime':int(parts[4]),'pool':int(parts[5]),'midHash':parts[6],'content':e.text or ''}
            rows[d['id']] = d
            count += 1
        (c.D/f'原始弹幕_{i}.xml').write_bytes(response.content)
        sources.append({'url':url,'kind':'XML','count':count})
    merged = sorted(rows.values(),key=lambda d:(d.get('progress',0),str(d['id'])))
    c.dump(c.D/'弹幕.json',merged)
    audit = {'media':media,'danmaku':len(merged),'sources':sources}
    c.dump(c.D/'媒体弹幕采集审计.json',audit)
    print(json.dumps(audit,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
