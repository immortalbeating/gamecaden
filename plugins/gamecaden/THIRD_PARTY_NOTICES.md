# Licenses and Third-Party Notices

Gamecaden's own code and documentation are provided under [MIT](LICENSE), copyright immortalbeating2. MIT applies to first-party contents; the following third-party components retain their original licenses.

## three.js

The review kit includes unmodified three.js 0.180.0 files under `panels/review-kit/vendor/three/`: `build/three.module.min.js`, `build/three.core.min.js` and, from `examples/jsm/`, the `GLTFLoader`, `FBXLoader`, `OBJLoader`, `OrbitControls`, `BufferGeometryUtils`, `NURBSCurve` and `NURBSUtils` addons, distributed under the MIT License. The same package's `examples/jsm/libs/fflate.module.js` (fflate 0.8.2 by 101arrowz, MIT, licence notice in its header) is included unmodified because `FBXLoader` imports it.

- Original package: [three-0.180.0.tgz](https://registry.npmjs.org/three/-/three-0.180.0.tgz).
- Project and source: [mrdoob/three.js](https://github.com/mrdoob/three.js), release r180.
- The original [license](panels/review-kit/vendor/three/LICENSE) accompanies every distribution.

## fflate

The unmodified fflate 0.8.2 module imported by FBXLoader is distributed under MIT, copyright 2023 Arjun Barrett. Its complete [copyright and permission notice](panels/review-kit/vendor/fflate/LICENSE) accompanies the module, in addition to the original file header. Source: [fflate v0.8.2](https://github.com/101arrowz/fflate/tree/v0.8.2).

Third-party notices apply to their own components. Caller-supplied game assets retain their source licenses.

## Bootstrap Icons

The project overview embeds five glyphs from [Bootstrap Icons v1.13.1](https://github.com/twbs/icons/tree/v1.13.1) as a local SVG sprite. Its original license follows.

The MIT License (MIT)

Copyright (c) 2019-2024 The Bootstrap Authors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
THE SOFTWARE.

## Python Dependencies and Design References

Python dependencies are installed in the caller's isolated environment; see [requirements](scripts/requirements.txt). Virtual environments and dependency packages are not bundled. Engine profiles cite official materials and explain workflow judgments; citations do not relicense upstream content under MIT.
