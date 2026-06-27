<template>
  <div class="app">
    <nav class="navbar">
      <span class="brand">AdRobot</span>
      <router-link to="/campaigns">Campaigns</router-link>
      <router-link to="/offers">Offers</router-link>
    </nav>
    <main class="content">
      <router-view />
    </main>
  </div>
</template>

<style>
.app { min-height: 100vh; }
.navbar {
  background: #2c3e50; color: #fff; padding: 10px 20px;
  display: flex; align-items: center; gap: 20px;
}
.navbar a { color: #ecf0f1; text-decoration: none; font-size: 14px; }
.navbar a.router-link-active { border-bottom: 2px solid #3498db; padding-bottom: 2px; }
.brand { font-weight: bold; font-size: 18px; margin-right: 20px; }
.content { max-width: 1200px; margin: 20px auto; padding: 0 20px; }
</style>
