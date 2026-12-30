const layer = (name, from, to, comment) => ({ name, severity: 'error', comment, from: { path: from }, to: { path: to } })
const R = '^renderer/src/'

// 부르는 방향: app → pages → features → common
module.exports = {
  forbidden: [
    layer('common-knows-nothing', R + 'common', R + '(app|pages|features)', 'common은 업무를 모른다'),
    layer('features-not-up', R + 'features', R + '(app|pages)', 'features는 위층을 부르지 않는다'),
    layer('pages-not-up', R + 'pages', R + 'app', 'pages는 app을 부르지 않는다'),
    {
      name: 'features-apart',
      severity: 'error',
      comment: '업무끼리는 부르지 않는다. events, original, feedback만 replay를 부를 수 있다',
      from: { path: R + 'features/([^/]+)/' },
      to: { path: R + 'features/', pathNot: [R + 'features/$1/', R + 'features/replay/'] },
    },
    {
      name: 'only-three-use-replay',
      severity: 'error',
      from: { path: R + 'features/(auth|homes|zones|settings)/' },
      to: { path: R + 'features/replay/' },
    },
    layer('renderer-only-shared', '^renderer', '^(main|preload|fake)/', '화면은 약속(shared)만 안다'),
    layer('fake-behind-services', '^main/(?!services/index)', '^fake/', '더미를 고르는 곳은 main/services/index.ts 한 곳이다'),
    { name: 'no-circular', severity: 'error', from: {}, to: { circular: true } },
  ],
  options: {
    tsConfig: { fileName: 'tsconfig.json' },
    tsPreCompilationDeps: true,
    doNotFollow: { path: 'node_modules' },
  },
}
