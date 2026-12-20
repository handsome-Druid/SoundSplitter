uv run nuitka `
    --standalone `
    --python-flag=-m `
    --python-flag=-OO `
    --output-dir=build `
    --enable-plugin=pyside6 `
    "--include-qt-plugins=qml,multimedia" `
    --lto=yes `
    --windows-console-mode=hide `
    --include-windows-runtime-dlls=no `
    --no-prefer-source-code `
    --nofollow-import-to=PySide6.QtWidgets `
    --noinclude-dlls=*qt6web*.dll `
    --noinclude-dlls=*qtweb*.dll `
    --noinclude-dlls=*quick3d*.dll `
    --noinclude-dlls=*pdf*.dll `
    --noinclude-dlls=*fluentwinui3*.dll `
    --noinclude-dlls=*imagine*.dll `
    --noinclude-dlls=*fusion*.dll `
    --noinclude-dlls=*universal*.dll `
    --noinclude-dlls=*qt6charts*.dll `
    --noinclude-dlls=*qt6graphs*.dll `
    --noinclude-dlls=*qt63d*.dll `
    --noinclude-dlls=*qt6datavisualization*.dll `
    --noinclude-dlls=*qt6location*.dll `
    --noinclude-dlls=*qt6positioning*.dll `
    --noinclude-dlls=*qt6sensors*.dll `
    --noinclude-dlls=*qt6remoteobjects*.dll `
    --noinclude-dlls=*qt6scxml*.dll `
    --noinclude-dlls=*qt6texttospeech*.dll `
    --noinclude-dlls=*opengl32sw.dll `
    --noinclude-dlls=*qt6test.dll `
    src\soundsplitter

bun -e "import { rcedit } from 'rcedit@latest'; await rcedit('build\\soundsplitter.dist\\soundsplitter.exe', { icon: 'assets/icon.ico' })"
