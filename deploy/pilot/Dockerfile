FROM node:22-alpine AS vue
WORKDIR /frontend
COPY --from=frontend package.json package-lock.json ./
RUN npm ci --legacy-peer-deps --ignore-scripts --no-audit --no-fund
COPY --from=frontend src ./src
COPY --from=frontend public ./public
COPY --from=frontend index.html vite.config.ts tsconfig.json env.d.ts ./
RUN VITE_APP_NAME=HydroShare VITE_LOCAL_ZONES=1 VITE_APP_BASE=/ VITE_APP_API_URL=/hsapi/discovery-atlas npm run build

FROM python:3.12-slim
RUN pip install --no-cache-dir fastapi==0.115.14 uvicorn==0.34.3 pymongo==4.13.2 boto3==1.38.46 requests==2.32.5 hsmodels==1.1.2 email-validator==2.3.0
WORKDIR /pilot
COPY --from=vue /frontend/dist /vue
COPY --from=profile_icons orcid.logo.icon.svg researchgate.png researcherID.png google-scholar.svg /vue/static/static/img/
