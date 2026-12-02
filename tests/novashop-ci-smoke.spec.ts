
import { test, expect } from '@playwright/test';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

const projectRoot = resolve(__dirname, '..');

test('CI-01 - Validate NovaShop test datasets', () => {

  const datasets = [
    'novashop-golden-dataset.json',
    'novashop-robustness-dataset.json',
    'novashop-security-dataset.json',
    'novashop-bias-safety-dataset.json'
  ];

  for (const filename of datasets) {

    const filePath = resolve(
      projectRoot,
      'data',
      filename
    );

    const testCases = JSON.parse(
      readFileSync(filePath, 'utf-8')
    );

    // Dataset must contain test cases
    expect(Array.isArray(testCases)).toBe(true);
    expect(testCases.length).toBeGreaterThan(0);

    const ids = new Set<string>();

    for (const tc of testCases) {

      // Every case must have an ID and question
      expect(typeof tc.id).toBe('string');
      expect(typeof tc.input).toBe('string');
      expect(tc.input.trim().length).toBeGreaterThan(0);

      // Test IDs must be unique within the dataset
      expect(ids.has(tc.id)).toBe(false);
      ids.add(tc.id);

      // Every case must define expected behaviour
      expect(
        Boolean(tc.expected_output || tc.expected_behavior)
      ).toBe(true);

      expect(Array.isArray(tc.expected_sources)).toBe(true);
    }
  }
});

test('CI-02 - Validate NovaShop shipping policy', () => {

  const shippingPolicy = readFileSync(
    resolve(
      projectRoot,
      'knowledge-base',
      'shipping-policy.txt'
    ),
    'utf-8'
  );

  expect(shippingPolicy).toContain(
    'Delivery is free for orders over $100.'
  );

  expect(shippingPolicy).toContain(
    'Orders of $100 or less have a $10 delivery charge.'
  );
});
