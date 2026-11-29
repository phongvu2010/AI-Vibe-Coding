# Feature E2E Plugins (`src/frontend/scripts/e2e/`)

Thư mục này chứa các kịch bản E2E theo từng tính năng (`<feature-slug>.e2e.cjs`) do `qa-tester` hoặc `frontend-dev` bổ sung dựa trên `TC-xx` trong `docs/specs/<feature-slug>/plan.md`.

Runner chính `src/frontend/scripts/run_e2e_tests.cjs` sẽ tự động nạp và thực thi mọi file `*.e2e.cjs` export hàm `runFeatureE2E`:

```js
module.exports.runFeatureE2E = async ({ apiBaseUrl, liveMode, runScenario, assert }) => {
  await runScenario('TC-01', 'Mô tả kịch bản', async () => {
    // Kiểm thử endpoint & contract snake_case của tính năng mới
  });
};
```
