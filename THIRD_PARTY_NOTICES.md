# Third-party notices

## Product licence

runit is licensed under the GNU General Public License v3.0 only. See `LICENSE`.

## What ships

A release of runit is a Python wheel and an sdist that hold the `runit` package
only. The wheel does not copy any other project's code or libraries into
itself. `pip` installs the two runtime dependencies from `pyproject.toml`
(`psutil` and `plotext`) next to it. Their licence texts are repeated below
because both licences ask for the copyright notice and the text to travel with
copies.

Each GitHub release carries CycloneDX 1.6 JSON `runit-python.cdx.json`, which
lists the resolved runtime dependencies at release time, with this file and
`LICENSE`. How it is built and checked is in the README, section "Licences and
SBOM".

This file is checked by `python tools/notices.py --check` in CI and in
`tools/build_sbom.sh`: each runtime dependency needs a section here, and the
licence text must match the file in the installed package. If a dependency
changes, update the section.

## Bundled shared libraries

None. The wheels of `psutil` 7.2.2 and `plotext` 6.1.0 for Linux (x86-64),
macOS (arm64) and Windows (x86-64) were listed and hold no `*.libs` or
`*.dylibs` folder. `psutil` has one compiled extension of its own per
platform. `plotext` has a compiled `kernel` file of its own. Both are under
the licence of their project, shown below.

## Packages

### psutil

BSD-3-Clause. https://github.com/giampaolo/psutil

```text
BSD 3-Clause License

Copyright (c) 2009, Jay Loden, Dave Daeschler, Giampaolo Rodola
All rights reserved.

Redistribution and use in source and binary forms, with or without modification,
are permitted provided that the following conditions are met:

 * Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

 * Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

 * Neither the name of the psutil authors nor the names of its contributors
   may be used to endorse or promote products derived from this software without
   specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT OWNER OR CONTRIBUTORS BE LIABLE FOR
ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES
(INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON
ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

### plotext

MIT. https://github.com/piccolomo/plotext

```text
MIT License

Copyright (c) 2021-2026 Savino Piccolomo

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Not shipped

The build tools in `requirements.lock` (`build`, `setuptools`,
`setuptools-scm`, `wheel` and their dependencies) and the SBOM tools in
`tools/requirements-sbom.txt` produce the release. They are not part of it and
are not listed here.

## Open items

None.
