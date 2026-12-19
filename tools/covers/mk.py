# -*- coding: utf-8 -*-
import importlib.util, sys, json
g = importlib.util.spec_from_file_location('gen', __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'gen.py'))
gen = importlib.util.module_from_spec(g); g.loader.exec_module(gen)
L='#EAF3F5'; G='#C9A227'
parts=['<svg class="ill" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 462 492">',
 '<rect x="126" y="86" width="210" height="270" rx="14" fill="'+L+'" opacity=".14" stroke="'+L+'" stroke-width="4"/>',
 '<path d="M276 86 h60 v60 z" fill="'+G+'" opacity=".55"/>']
for y in (150,186,222,258):
    parts.append('<line x1="158" y1="%d" x2="304" y2="%d" stroke="%s" stroke-width="5" stroke-linecap="round" opacity=".85"/>'%(y,y,L))
parts.append('<line x1="158" y1="294" x2="240" y2="294" stroke="'+L+'" stroke-width="5" stroke-linecap="round" opacity=".85"/>')
parts.append('<circle cx="231" cy="380" r="46" fill="'+G+'"/>')
parts.append('<path d="M231 356 v34" stroke="#1E5A72" stroke-width="7" stroke-linecap="round"/>')
parts.append('<path d="M231 400 l-15 -18 h30 z" fill="#1E5A72"/>')
parts.append('</svg>')
gen.ILLS.update({'pdfdoc':''.join(parts)})
spec=json.load(open(sys.argv[1],encoding='utf-8'))
print(gen.build(spec))
