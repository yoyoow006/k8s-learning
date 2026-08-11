import { strict as assert } from 'node:assert';

// 以 ESM 方式加载 filename.js（它用 UMD 风格同时暴露 module.exports 与 window 全局）
const url = new URL('../docs/javascripts/filename.js', import.meta.url).href;
const mod = await import(url);
const { deriveFilename } = mod;

// 1. YAML 含 metadata.name → 用资源名
const pod = "apiVersion: v1\nkind: Pod\nmetadata:\n  name: nginx-pod\nspec:\n  containers: []\n";
assert.equal(deriveFilename(pod, 'yaml', 1), 'nginx-pod.yaml');

// 2. YAML 含 kind 无 name → kind 小写
const dep = "apiVersion: apps/v1\nkind: Deployment\nmetadata:\n  labels:\n    app: x\n";
assert.equal(deriveFilename(dep, 'yaml', 2), 'deployment.yaml');

// 3. YAML 两者都无 → snippet 序号
assert.equal(deriveFilename("foo: bar\n", 'yaml', 3), 'snippet-03.yaml');

// 4. language- 前缀
assert.equal(deriveFilename(pod, 'language-yaml', 1), 'nginx-pod.yaml');

// 5. bash → .sh
assert.equal(deriveFilename("kubectl get pods\n", 'bash', 1), 'commands-01.sh');

// 6. json → .json
assert.equal(deriveFilename('{"a":1}', 'json', 1), 'data-01.json');

// 7. 未知语言 → .txt
assert.equal(deriveFilename('hello', 'text', 1), 'snippet-01.txt');

// 8. 空语言 → .txt
assert.equal(deriveFilename('hello', '', 1), 'snippet-01.txt');

console.log('test_filename.mjs: all passed');
