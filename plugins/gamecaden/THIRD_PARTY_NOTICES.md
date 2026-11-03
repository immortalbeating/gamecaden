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

## Python Dependencies and Design References

Python dependencies are installed in the caller's isolated environment; see [requirements](scripts/requirements.txt). Virtual environments and dependency packages are not bundled. Engine profiles cite official materials and explain workflow judgments; citations do not relicense upstream content under MIT.
