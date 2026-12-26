import sys
s = open('/home/lr/ProjectLab/lab10_11/dashboard/dashboard.html', encoding='utf-8').read()
i = s.rfind('<script>')
j = s.rfind('</script>')
open('/mnt/d/ClaudeCode/projects/ProLab/maps/_dash_inline.js', 'w', encoding='utf-8').write(s[i + 8:j])
print('extracted', j - i, 'bytes')
