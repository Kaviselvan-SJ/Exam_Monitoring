import { parseTabMetadata } from '../src/queryParser';

describe('queryParser telemetry metadata extraction', () => {
  test('extracts Google search query and page title', () => {
    const url = 'https://www.google.com/search?q=binary+search+java&client=firefox-b-d';
    const result = parseTabMetadata(url, 'binary search java - Google Search');

    expect(result).not.toBeNull();
    expect(result?.isSearch).toBe(true);
    expect(result?.searchEngine).toBe('Google');
    expect(result?.query).toBe('binary search java');
    expect(result?.domain).toBe('google.com');
    expect(result?.title).toBe('binary search java - Google Search');
    expect(result?.isAiTool).toBe(false);
  });

  test('identifies AI tool domain interactions', () => {
    const url = 'https://chatgpt.com/c/66e0123-abc';
    const result = parseTabMetadata(url, 'ChatGPT');

    expect(result).not.toBeNull();
    expect(result?.isAiTool).toBe(true);
    expect(result?.domain).toBe('chatgpt.com');
  });

  test('extracts YouTube search queries', () => {
    const url = 'https://www.youtube.com/results?search_query=dijkstra+algorithm+tutorial';
    const result = parseTabMetadata(url, 'dijkstra algorithm tutorial - YouTube');

    expect(result).not.toBeNull();
    expect(result?.isSearch).toBe(true);
    expect(result?.searchEngine).toBe('YouTube');
    expect(result?.query).toBe('dijkstra algorithm tutorial');
  });

  test('ignores chrome browser internal URLs', () => {
    const url = 'chrome://extensions';
    const result = parseTabMetadata(url);

    expect(result).toBeNull();
  });
});
