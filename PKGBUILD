# Maintainer: Sebastien Rousseau <contact@beonux.com>
pkgname=beonux-ai
pkgver=0.0.1
pkgrel=1
pkgdesc='The offline assistant of Beonux, off until you turn it on'
arch=('any')
url='https://github.com/beonux/beonux-ai'
license=('MIT OR Apache-2.0')
depends=('bash' 'python' 'systemd')
optdepends=('llama-cpp: answers from the local model')

package() {
    cd "$startdir"
    make install DESTDIR="$pkgdir"
    install -Dm644 -t "$pkgdir/usr/share/licenses/$pkgname" LICENSE LICENSES/{Apache-2.0,MIT}.txt
}
