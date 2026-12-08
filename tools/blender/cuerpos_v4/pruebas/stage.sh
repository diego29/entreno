# stage.sh NAME SRCDIR [VISOR_HTML]  -> /home/claude/st/NAME/public con modelos del cuerpo de SRCDIR (si existen)
N=$1;S=$2;VH=${3:-/home/claude/entreno/public/anim/visor-ejercicios.html}
D=/home/claude/st/$N/public;rm -rf /home/claude/st/$N;mkdir -p $D/anim/modelos
for f in /home/claude/entreno/public/*;do [ "$(basename $f)" != anim ] && ln -s $f $D/;done
for f in /home/claude/entreno/public/anim/*;do b=$(basename $f);[ $b != modelos ] && [ $b != visor-ejercicios.html ] && ln -s $f $D/anim/;done
cp $VH $D/anim/visor-ejercicios.html
for f in /home/claude/entreno/public/anim/modelos/*;do ln -s $f $D/anim/modelos/;done
for w in hombre mujer;do for x in .fbx _n.jpg _ao.jpg;do [ -f $S/$w$x ] && ln -sf $S/$w$x $D/anim/modelos/$w$x;done;done
echo $D
