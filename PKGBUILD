# Maintainer: sabb4th <eliassabat2@gmail.com>
pkgname=omayt
pkgver=1.6.0
pkgrel=1
pkgdesc="Omarchy YouTube TUI with Sixel/Kitty HD thumbnails, Cava FFT, and VA-API"
arch=('any')
url="https://github.com/sabb4th/omayt"
license=('MIT')
depends=('python' 'fzf' 'yt-dlp' 'mpv' 'ffmpeg' 'libsixel')
optdepends=(
  'chafa: fallback terminal graphics renderer'
  'wl-clipboard: copy video URLs to Wayland clipboard'
  'libnotify: desktop notifications when copying links'
)
source=("$pkgname-$pkgver.tar.gz::https://github.com/sabb4th/omayt/archive/refs/tags/v$pkgver.tar.gz")
sha256sums=('4ef298292d64a44f2ee23b05b51f742809891066731e2570e335ad1b4679d12e')

package() {
  cd "$srcdir/$pkgname-$pkgver"
  install -Dm755 omayt "$pkgdir/usr/bin/omayt"
  install -Dm644 LICENSE "$pkgdir/usr/share/licenses/$pkgname/LICENSE"
  install -Dm644 README.md "$pkgdir/usr/share/doc/$pkgname/README.md"
  install -Dm644 README.pt-BR.md "$pkgdir/usr/share/doc/$pkgname/README.pt-BR.md"
  install -Dm644 README.fr.md "$pkgdir/usr/share/doc/$pkgname/README.fr.md"
}
