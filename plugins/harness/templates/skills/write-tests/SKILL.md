---
name: write-tests
description: Write tests for code just written in {{project}}, using Arrange-Act-Assert, covering happy paths, edge cases, errors and user flows. Use when the user asks to write or add tests, or right after code is built and needs coverage.
---
<!-- harness-template: write-tests v1. Edit freely; this copy belongs to {{project}}. -->

# Write Tests

**Tests are promises.** Review the code written above and test it. A test that cannot fail is not a test.

## This project

| | |
|---|---|
| Product | {{what}} |
| Stack | {{stack}} |
| Run tests | `{{test_cmd}}` |
| Prove it all | `{{verify}}` |
| Must not | {{must_not}} |

## Steps

1. **Find what was built:** new or changed functions, components, routes, flows.
2. **Find the existing test style:** open the nearest existing test file and copy its imports, helpers and naming. Don't introduce a second test framework.
3. **Write tests (Arrange, Act, Assert)** next to the existing ones.
4. **Prove each test can fail:** break the code or the expectation once, watch the test fail, then restore it.
5. **Run** `{{test_cmd}}`, then `{{verify}}`. All green, no skips added.

## Required categories

- [ ] **Happy path:** the main flow works
- [ ] **Edge cases:** empty, null, zero, one, many, very long, unicode
- [ ] **Error paths:** bad input and failing dependencies are handled and reported
- [ ] **Regression:** for a bug fix, a test that failed before the fix
{{#web}}
- [ ] **Interaction:** clicks, keyboard and focus behave
- [ ] **Accessibility:** roles and labels exist (query by role, not by class)
{{/web}}
{{#enterprise}}
- [ ] **Tenant isolation:** tenant A cannot read or change tenant B's data
{{/enterprise}}

## Example shape

{{#web}}
```ts
it("shows an error when the email is invalid", async () => {
  // Arrange
  render(<SignupForm />);
  // Act
  await userEvent.type(screen.getByRole("textbox", { name: /email/i }), "nope");
  await userEvent.click(screen.getByRole("button", { name: /sign up/i }));
  // Assert
  expect(screen.getByRole("alert")).toHaveTextContent(/valid email/i);
});
```
{{/web}}
{{#python}}
```python
def test_rejects_negative_quantity():
    # Arrange
    cart = Cart()
    # Act / Assert
    with pytest.raises(ValueError, match="quantity"):
        cart.add("sku-1", quantity=-1)
```
{{/python}}

## Quality rules

- Test behaviour the user or caller sees, not private implementation details.
- One reason to fail per test. The name says what broke.
- No sleeps; wait for conditions. No network; fake it at the boundary.
- Mock only what you don't own. Over-mocked tests pass while production breaks.
- Don't test the framework or third-party libraries.

## Output

List each test added (file and name), what it proves, and the output of `{{test_cmd}}`.
