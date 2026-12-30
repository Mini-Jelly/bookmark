import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DIST_DIR = Path(__file__).resolve().parent.parent / 'dist'


def main():
    try:
        port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    except ValueError:
        sys.exit('端口必须是整数，例如 python script/serve.py 8081')
    if not 1 <= port <= 65535:
        sys.exit('端口范围必须在 1 到 65535 之间')
    if not (DIST_DIR / 'index.html').is_file():
        sys.exit('未找到 dist/index.html，请先运行 python script/build.py')

    if not (DIST_DIR / 'data.json').is_file():
        print('提示：dist/data.json 尚未生成，解锁会提示数据加载失败。', flush=True)

    # 只绑定本机回环地址，避免本地明文预览把书签暴露给局域网
    handler = partial(SimpleHTTPRequestHandler, directory=str(DIST_DIR))
    try:
        server = ThreadingHTTPServer(('127.0.0.1', port), handler)
    except OSError as error:
        sys.exit(f'预览服务启动失败（端口 {port} 可能被占用）: {error}')

    print(f'本地预览地址: http://localhost:{port} （仅本机可访问，Ctrl+C 停止）', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
