import React from 'react';
import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import LocationSearch from '../LocationSearch.jsx';

describe('LocationSearch', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('displays matching locations and calls onSelectLocation without auto-selecting', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        locations: [
          {
            id: '1',
            name: 'Shimla',
            admin1: 'Himachal Pradesh',
            country: 'India',
            label: 'Shimla, Himachal Pradesh, India',
            latitude: 31.1048,
            longitude: 77.1734,
            timezone: 'Asia/Kolkata',
          },
        ],
      }),
    });

    const onQueryChange = vi.fn();
    const onSelectLocation = vi.fn();

    render(
      <LocationSearch
        apiBase="http://127.0.0.1:8000"
        query="Shimla"
        onQueryChange={onQueryChange}
        selectedLocation={null}
        onSelectLocation={onSelectLocation}
      />
    );

    await waitFor(() => expect(screen.getByRole('option')).toBeInTheDocument());
    expect(onSelectLocation).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole('option'));
    expect(onSelectLocation).toHaveBeenCalledWith(
      expect.objectContaining({ label: 'Shimla, Himachal Pradesh, India' })
    );
  });

  it('shows empty state when no locations match', async () => {
    global.fetch = vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({ locations: [] }),
    });

    render(
      <LocationSearch
        apiBase="http://127.0.0.1:8000"
        query="Xyzzytown"
        onQueryChange={() => {}}
        selectedLocation={null}
        onSelectLocation={() => {}}
      />
    );

    await waitFor(() =>
      expect(screen.getByText(/No matching locations found/i)).toBeInTheDocument()
    );
  });

  it('shows error state when network request fails', async () => {
    global.fetch = vi.fn().mockRejectedValue(new Error('Network down'));

    render(
      <LocationSearch
        apiBase="http://127.0.0.1:8000"
        query="Leh"
        onQueryChange={() => {}}
        selectedLocation={null}
        onSelectLocation={() => {}}
      />
    );

    await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent('Network down'));
  });
});
