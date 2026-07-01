});
    });

    it('should require authentication', async () => {
      const response = await request(app)
        .get('/[resource]')
        .expect(401);

      expect(response.body).toMatchObject({
        code: 'UNAUTHORIZED',
        message: 'Authentication required'
      });
    });
  });

  describe('DELETE /[resource]/:id', () => {
    it('should delete a [resource]', async () => {
      const created = await createTestResource();
      
      await request(app)
        .delete(`/[resource]/${created.id}`)
        .set('Authorization', `Bearer ${authToken}`)
        .expect(204);
      
      // Verify deletion
      const fetched = await get ResourceById(created.id);
      expect(fetched).toBeNull();
    });
  });
});
```

**Step 2.6:** Run tests and iterate
```
Action: terminal(
  command="cd ~/codeforge/[project] && npm run test -- [resource].api.test.ts --reporter=verbose",
  timeout=300
)

If tests fail:
  1. Read failure output
  2. Identify root cause (logic error, typo, missing mock)
  3. Apply fix via patch()
  4. Re-run tests
  5. Repeat until all pass

Action: terminal(
  command="cd ~/codeforge/[project] && npm run test:coverage -- --threshold=80",
  timeout=300
)

If coverage < 80%:
  1. Identify uncovered branches
  2. Write additional edge case tests
  3. Re-run until threshold met
```