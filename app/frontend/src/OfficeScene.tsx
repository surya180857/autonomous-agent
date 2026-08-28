import { useEffect, useRef } from 'react';
import * as PIXI from 'pixi.js';
import type { TiledMap } from './scene/office/TiledMapRenderer';
import { TiledMapRenderer } from './scene/office/TiledMapRenderer';
import { Character } from './scene/office/Character';
import type { OfficeCharacterName } from './scene/office/cast';
import { getCastFrames } from './scene/office/cast';

export interface OfficeSceneProps {
  agentState: any;
  logs?: string[];
}

export function OfficeScene({ agentState }: OfficeSceneProps) {
  const canvasRef = useRef<HTMLDivElement>(null);
  const appRef = useRef<PIXI.Application | null>(null);
  const charactersRef = useRef<Record<string, Character>>({});

  useEffect(() => {
    let active = true;

    const init = async () => {
      if (!canvasRef.current) return;
      
      const app = new PIXI.Application();
      await app.init({ 
        background: '#0d1117', 
        resizeTo: canvasRef.current,
        resolution: window.devicePixelRatio || 1,
        autoDensity: true,
      });
      PIXI.TextureStyle.defaultOptions.scaleMode = 'nearest';
      
      if (!active) return;
      canvasRef.current.appendChild(app.canvas);
      appRef.current = app;

      const mapRes = await fetch('/maps/office.tmj');
      const mapData = await mapRes.json() as TiledMap;
      
      const texOffice = await PIXI.Assets.load('/tilesets/office-tileset.png');
      const texFloors = await PIXI.Assets.load('/tilesets/a5-office-floors-walls.png');
      const texInteriors = await PIXI.Assets.load('/tilesets/interiors.png');
      
      const mapRenderer = new TiledMapRenderer(mapData, [texOffice, texFloors, texInteriors]);
      
      const mapContainer = mapRenderer.getContainer();
      mapContainer.scale.set(2);
      
      mapContainer.x = (app.screen.width - mapData.width * mapData.tilewidth * 2) / 2;
      mapContainer.y = (app.screen.height - mapData.height * mapData.tileheight * 2) / 2;
      
      app.stage.addChild(mapContainer);

      const createChar = async (id: string, role: OfficeCharacterName, spawnName: string, color: number) => {
        const frames = await getCastFrames(role);
        const spawn = mapRenderer.getSpawnPoint(spawnName) || { x: 5, y: 5 };
        
        const char = new Character({
          agentId: id,
          mapRenderer,
          frames,
          seatTile: spawn,
          glowColor: color,
        });
        
        mapRenderer.getCharacterContainer().addChild(char.sprite.container);
        mapRenderer.getCharacterContainer().addChild(char.thoughtBubble.container);
        charactersRef.current[id] = char;
        char.sitAtDesk(false);
        char.isVisible = true;
      };

      await createChar('meta', 'michael', 'desk-ceo', 0x58a6ff);
      await createChar('risk', 'dwight', 'desk-team-lead', 0x238636);
      await createChar('research', 'jim', 'desk-market-researcher', 0xda3633);

      app.ticker.add((ticker) => {
        const dt = ticker.deltaTime / 60;
        for (const char of Object.values(charactersRef.current)) {
          char.update(dt);
        }
      });
    };

    init();

    return () => {
      active = false;
      if (appRef.current) {
        appRef.current.destroy(true, { children: true, texture: true });
      }
    };
  }, []);

  useEffect(() => {
    const chars = charactersRef.current;
    if (!chars['meta'] || !agentState) return;

    const metaChar = chars['meta'];
    const riskChar = chars['risk'];
    const resChar = chars['research'];

    if (agentState.status.includes('Scan') || agentState.status.includes('Research')) {
      resChar.sitAtDesk(true);
      resChar.thoughtBubble.show('Researching market...');
      metaChar.sitAtDesk(true);
      metaChar.thoughtBubble.show('Reviewing...');
      riskChar.sitAtDesk(false);
      riskChar.thoughtBubble.hide();
    } else if (agentState.status.includes('Risk')) {
      riskChar.sitAtDesk(true);
      riskChar.thoughtBubble.show('Calculating VaR...');
      resChar.sitAtDesk(false);
      resChar.thoughtBubble.hide();
      metaChar.sitAtDesk(false);
      metaChar.thoughtBubble.hide();
    } else {
      metaChar.sitAtDesk(false);
      metaChar.thoughtBubble.hide();
      riskChar.sitAtDesk(false);
      riskChar.thoughtBubble.hide();
      resChar.sitAtDesk(false);
      resChar.thoughtBubble.hide();
    }

  }, [agentState]);

  return <div style={{ width: '100%', height: '100%' }} ref={canvasRef} />;
}
