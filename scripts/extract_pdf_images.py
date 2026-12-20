import sys, os
import pypdf

pdf = sys.argv[1]
outdir = sys.argv[2]
os.makedirs(outdir, exist_ok=True)
r = pypdf.PdfReader(pdf)
for i, pg in enumerate(r.pages):
    try:
        imgs = pg.images
        print('page', i, 'images', len(imgs), [im.name for im in imgs][:8])
        for j, im in enumerate(imgs):
            name = os.path.join(outdir, 'p%d_%d_%s' % (i, j, os.path.basename(im.name)))
            with open(name, 'wb') as f:
                f.write(im.data)
            print('  wrote', name, len(im.data))
    except Exception as e:
        print('page', i, 'err', e)
