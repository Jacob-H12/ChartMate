'use strict';
const release = process.env.CHARTMATE_RELEASE === '1';
module.exports = {
  appId: 'org.chartmate.desktop', productName: 'ChartMate',
  directories: {output: 'dist', buildResources: 'build'},
  files: ['desktop/**/*', 'package.json'], asar: true,
  extraResources: [{from: 'runtime', to: 'runtime'}, {from: 'THIRD_PARTY.md', to: 'THIRD_PARTY.md'}],
  artifactName: 'ChartMate-${version}-mac-${arch}.${ext}',
  mac: {
    target: [{target: 'dmg', arch: ['arm64']}],
    category: 'public.app-category.productivity', minimumSystemVersion: '14.0',
    identity: release ? process.env.CSC_NAME : '-',
    hardenedRuntime: release, notarize: false,
    entitlements: 'build/entitlements.plist', entitlementsInherit: 'build/entitlements.plist',
    extendInfo: {NSMicrophoneUsageDescription: 'ChartMate records your spoken observations for local transcription.'}
  },
  afterPack: './scripts/sign-runtime.cjs',
  dmg: {title: 'ChartMate', contents: [{x: 150, y: 180}, {x: 430, y: 180, type: 'link', path: '/Applications'}]}
};
