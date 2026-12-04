import { readdirSync, readFileSync } from "node:fs";
import { dirname, join, relative, resolve, sep } from "node:path";
import ts from "typescript";
import { expect, test } from "vitest";

const root = resolve("src");

function sources(folder: string): string[] {
  return readdirSync(folder, { withFileTypes: true }).flatMap((entry) => {
    const file = join(folder, entry.name);
    return entry.isDirectory() ? sources(file) : /\.tsx?$/.test(file) ? [file] : [];
  });
}

test("imports respect ownership and runtime dependencies have no cycles", () => {
  const files = sources(root);
  const known = new Set(files);
  const graph = new Map<string, string[]>();
  for (const file of files) {
    const source = ts.createSourceFile(
      file,
      readFileSync(file, "utf8"),
      ts.ScriptTarget.Latest,
      true,
    );
    const dependencies: string[] = [];
    for (const node of source.statements) {
      if (!ts.isImportDeclaration(node) || !ts.isStringLiteral(node.moduleSpecifier)) continue;
      const name = node.moduleSpecifier.text;
      const base = name.startsWith("@/")
        ? resolve(root, name.slice(2))
        : name.startsWith(".")
          ? resolve(dirname(file), name)
          : null;
      if (!base) continue;
      if (file.startsWith(join(root, "shared") + sep)) {
        expect(base.startsWith(join(root, "features") + sep), file).toBe(false);
        expect(base.startsWith(join(root, "app") + sep), file).toBe(false);
      }
      if (file.startsWith(join(root, "features") + sep)) {
        expect(base.startsWith(join(root, "app") + sep), file).toBe(false);
      }
      if (node.importClause?.isTypeOnly) continue;
      const bindings = node.importClause?.namedBindings;
      if (
        bindings &&
        ts.isNamedImports(bindings) &&
        bindings.elements.every((item) => item.isTypeOnly)
      )
        continue;
      const target = [base, `${base}.ts`, `${base}.tsx`].find((item) => known.has(item));
      if (target) dependencies.push(target);
    }
    graph.set(file, dependencies);
  }
  const visited = new Set<string>();
  function visit(file: string, stack: string[]) {
    expect(
      stack,
      `Import cycle: ${[...stack, file].map((p) => relative(root, p)).join(" -> ")}`,
    ).not.toContain(file);
    if (visited.has(file)) return;
    for (const dependency of graph.get(file) || []) visit(dependency, [...stack, file]);
    visited.add(file);
  }
  for (const file of files) visit(file, []);
});
